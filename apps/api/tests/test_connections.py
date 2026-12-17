import base64
import io
from datetime import UTC, datetime, timedelta

from openpyxl import Workbook
from test_auth_and_tenant_isolation import client, register, set_membership  # noqa: F401

from millos_api.importing import ImportInput, preview


def test_gateway_mapping_is_tenant_scoped_and_authorized(client):  # noqa: F811
    token, tenant = register(client, "mapping-owner@example.com", "Mapping mill")
    headers = {"Authorization": f"Bearer {token}", "X-Mill-ID": str(tenant)}
    gateway = client.post(
        "/api/v1/connections/gateways",
        headers=headers,
        json={"name": "Read-only edge", "mode": "test", "metric_keys": ["cane_rate"]},
    ).json()
    url = f"/api/v1/connections/gateways/{gateway['id']}/mappings"
    payload = {
        "source_tag": "ns=4;s=Factory.CaneRate",
        "metric_key": "cane_rate",
        "source_unit": "kg/h",
        "scale": 0.001,
        "minimum": 0,
        "maximum": 500,
    }
    assert client.post(url, headers=headers, json=payload).status_code == 200
    assert client.post(url, headers=headers, json=payload).status_code == 200
    rows = client.get(url, headers=headers).json()
    assert len(rows) == 1 and rows[0]["target_unit"] == "t/h"
    forbidden = client.post(url, headers=headers, json={**payload, "metric_key": "steam_rate"})
    assert forbidden.status_code == 422
    other, other_tenant = register(client, "mapping-other@example.com", "Other mill")
    foreign = {"Authorization": f"Bearer {other}", "X-Mill-ID": str(other_tenant)}
    assert client.get(url, headers=foreign).status_code == 404


def csv_payload(body):
    return {
        "filename": "readings.csv",
        "content": base64.b64encode(body.encode()).decode(),
        "timestamp_column": "timestamp",
        "utc_offset_minutes": 330,
    }


def test_future_schedule_has_actionable_errors_and_keeps_valid_preview():
    now = datetime(2026, 12, 16, 10, 55, 5, tzinfo=UTC)
    start = datetime(2026, 12, 16, 10, 44, 24, 844000, tzinfo=UTC)
    lines = ["timestamp,metric_key,value,unit"]
    for minute in range(50):
        at = start + timedelta(minutes=minute)
        lines.extend(
            [
                f"{at.isoformat()},cane_rate,250,t/h",
                f"{(at + timedelta(milliseconds=8)).isoformat()},power_generated,18,MW",
            ]
        )
    _, rows, errors = preview(ImportInput(**csv_payload("\n".join(lines))), now=now)
    assert len(rows) == 32
    assert len(errors) == 68
    assert errors[0]["row"] == 34
    assert errors[0]["code"] == "future_timestamp"
    assert errors[0]["column"] == "timestamp"
    assert errors[0]["value"].startswith("2026-12-16T11:00:24")
    assert "server clock" in errors[0]["message"]
    _, _, invalid = preview(
        ImportInput(**csv_payload("timestamp,metric_key,value,unit\nnot-a-date,cane_rate,250,t/h")),
        now=now,
    )
    assert invalid[0]["code"] == "invalid_timestamp"


def test_xlsx_conversion_dates_and_invalid_cells():
    book = Workbook()
    sheet = book.active
    sheet.append(["timestamp", "Cane", "Power"])
    sheet.append([datetime(2026, 1, 1, 12), 250000, 18000])
    output = io.BytesIO()
    book.save(output)
    payload = ImportInput(
        filename="plant.xlsx",
        content=base64.b64encode(output.getvalue()).decode(),
        timestamp_column="timestamp",
        columns=[
            {"column": "Cane", "metric_key": "cane_rate", "unit": "kg/h"},
            {"column": "Power", "metric_key": "power_generated", "unit": "kW"},
        ],
    )
    _, rows, errors = preview(payload)
    assert not errors
    assert rows[0]["value"] == 250
    assert rows[1]["value"] == 18
    assert rows[0]["event_at"] == "2026-01-01T06:30:00+00:00"
    sheet["B2"] = "=100*250"
    output = io.BytesIO()
    book.save(output)
    payload.content = base64.b64encode(output.getvalue()).decode()
    assert preview(payload)[2]
    for bad in ("NaN", "-1", "", "=1+2", "inf"):
        assert preview(
            ImportInput(
                **csv_payload(f"timestamp,metric_key,value,unit\n2026-01-01,cane_rate,{bad},t/h")
            )
        )[2]


def test_long_format_import_normalizes_descriptive_metric_aliases():
    now = datetime.now(UTC)
    at = (now - timedelta(minutes=1)).isoformat()
    body = "\n".join(
        [
            "timestamp,metric_key,value,unit",
            f"{at},sugar_production,27.7,t/h",
            f"{at},pol_extraction,96.9,%",
            f"{at},process_steam,104.7,t/h",
            f"{at},unaccounted_mass,1.9,t/h",
        ]
    )

    _, rows, errors = preview(ImportInput(**csv_payload(body)), now=now)

    assert not errors
    assert [(row["metric_key"], row["unit"]) for row in rows] == [
        ("sugar_rate", "t/h"),
        ("extraction", "%"),
        ("steam_rate", "t/h"),
        ("loss_rate", "t/h"),
    ]


def test_import_preview_commit_dedup_conflicts_and_tenant_permissions(client):  # noqa: F811
    token, mill = register(client, "import@example.com", "Import mill")
    other, _ = register(client, "outside@example.com", "Outside")
    headers = {"Authorization": f"Bearer {token}"}
    outside = {"Authorization": f"Bearer {other}"}
    path = "/api/v1/connections"
    sample = client.get(f"{path}/template", headers=headers)
    assert sample.status_code == 200
    _, sample_rows, sample_errors = preview(ImportInput(**csv_payload(sample.json()["csv"])))
    assert not sample_errors and len(sample_rows) == 2
    assert sample_rows[0]["event_at"] == sample_rows[1]["event_at"]
    at = (datetime.now(UTC) - timedelta(minutes=1)).isoformat()
    payload = csv_payload(
        f"timestamp,metric_key,value,unit\n{at},cane_rate,250000,kg/h\n{at},sugar_rate,27,t/h"
    )
    assert client.post(f"{path}/imports/preview", json=payload).status_code == 401
    p = client.post(f"{path}/imports/preview", headers=headers, json=payload)
    assert p.status_code == 200, p.text
    item = p.json()
    assert item["count"] == 2 and not item["errors"]
    assert not client.get("/api/v1/process/view", headers=headers).json()["history"]
    commit = f"{path}/imports/{item['id']}/commit"
    assert client.post(commit, headers=outside).status_code == 404
    assert client.get(f"{path}/imports", headers=outside).json() == []
    assert client.post(commit, headers=headers).json() == {"inserted": 2, "duplicates": 0}
    assert client.post(commit, headers=headers).json()["inserted"] == 2
    p = client.post(f"{path}/imports/preview", headers=headers, json=payload).json()
    assert (
        client.post(f"{path}/imports/{p['id']}/commit", headers=headers).json()["duplicates"] == 2
    )
    v = client.get("/api/v1/process/view", headers=headers).json()
    assert len(v["history"]) == 1
    assert v["balances"]["recovery_percent"] == 10.8
    conflict = csv_payload(
        f"timestamp,metric_key,value,unit\n{at},power_generated,18,MW\n{at},cane_rate,999,t/h"
    )
    p = client.post(f"{path}/imports/preview", headers=headers, json=conflict).json()
    assert client.post(f"{path}/imports/{p['id']}/commit", headers=headers).status_code == 409
    assert (
        "power_generated"
        not in client.get("/api/v1/process/view", headers=headers).json()["latest"]["values"]
    )
    invalid = csv_payload(
        f"timestamp,metric_key,value,unit\n{at},cane_rate,250,t/h\n{at},cane_rate,250,t/h"
    )
    p = client.post(f"{path}/imports/preview", headers=headers, json=invalid).json()
    assert p["errors"]
    assert client.post(f"{path}/imports/{p['id']}/commit", headers=headers).status_code == 422
    set_membership("import@example.com", mill, "operator")
    assert client.post(f"{path}/imports/preview", headers=headers, json=payload).status_code == 403
    assert (
        client.post(
            f"{path}/gateways", headers=headers, json={"name": "x", "metric_keys": ["cane_rate"]}
        ).status_code
        == 403
    )


def test_gateway_scope_retry_revocation_quality_and_test_isolation(client):  # noqa: F811
    token, mill = register(client, "gateway@example.com", "Gateway mill")
    other, outside_mill = register(client, "gateway-other@example.com", "Outside")
    headers = {"Authorization": f"Bearer {token}"}
    path = "/api/v1/connections"
    p = client.post(
        f"{path}/gateways",
        headers=headers,
        json={"name": "Test", "mode": "test", "metric_keys": ["cane_rate"]},
    )
    assert p.status_code == 200, p.text
    device = p.json()
    auth = {"Authorization": f"Bearer {device['token']}", "X-Mill-ID": str(mill)}
    payload = {
        "mode": "test",
        "readings": [
            {
                "metric_key": "cane_rate",
                "value": 250,
                "unit": "t/h",
                "event_at": datetime.now(UTC).isoformat(),
            }
        ],
    }
    assert (
        client.post(
            f"{path}/ingest", headers={**auth, "X-Mill-ID": str(outside_mill)}, json=payload
        ).status_code
        == 401
    )
    assert (
        client.post(
            f"{path}/ingest", headers=auth, json={**payload, "mode": "recorded"}
        ).status_code
        == 403
    )
    assert client.post(f"{path}/ingest", headers=auth, json=payload).json()["inserted"] == 1
    assert client.post(f"{path}/ingest", headers=auth, json=payload).json()["duplicates"] == 1
    assert not client.get("/api/v1/process/view", headers=headers).json()["history"]
    assert (
        client.get("/api/v1/process/view?mode=test", headers=headers).json()["latest"]["values"][
            "cane_rate"
        ]
        == 250
    )
    # Credential cannot be used to access user endpoints or provision more credentials.
    assert client.get(f"{path}/gateways", headers=auth).status_code == 401
    assert "token" not in client.get(f"{path}/gateways", headers=headers).text
    assert (
        client.post(
            f"{path}/gateways/{device['id']}/revoke", headers={"Authorization": f"Bearer {other}"}
        ).status_code
        == 404
    )
    assert client.post(f"{path}/gateways/{device['id']}/revoke", headers=headers).status_code == 200
    assert client.post(f"{path}/ingest", headers=auth, json=payload).status_code == 401
    live = client.post(
        f"{path}/gateways",
        headers=headers,
        json={"name": "Plant", "mode": "recorded", "metric_keys": ["cane_rate"]},
    ).json()
    auth["Authorization"] = f"Bearer {live['token']}"
    payload["mode"] = "recorded"
    payload["readings"][0]["event_at"] = (datetime.now(UTC) - timedelta(minutes=2)).isoformat()
    assert client.post(f"{path}/ingest", headers=auth, json=payload).status_code == 200
    view = client.get("/api/v1/process/view", headers=headers).json()
    assert view["statuses"]["cane_rate"]["stale"]
    payload["readings"][0].update(event_at=datetime.now(UTC).isoformat(), quality="bad", value=999)
    assert client.post(f"{path}/ingest", headers=auth, json=payload).status_code == 200
    view = client.get("/api/v1/process/view", headers=headers).json()
    assert view["latest"]["values"]["cane_rate"] is None
    assert view["statuses"]["cane_rate"]["quality"] == "bad"
    assert view["alerts"] == []
    payload["readings"][0]["metric_key"] = "power_used"
    payload["readings"][0]["unit"] = "MW"
    assert client.post(f"{path}/ingest", headers=auth, json=payload).status_code == 403
