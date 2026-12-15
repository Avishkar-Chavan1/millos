import pytest
from test_auth_and_tenant_isolation import client, register, set_membership  # noqa: F401

from millos_api.biomass import dataset, import_rows, parse_number


def test_public_source_import_and_conversions():
    source = dataset()
    assert source["sha256"] == "b7d525889024d24a71b1c9ed8619c09d879423ae417aef42875224145ef8f6be"
    assert source["total_rows"] == 30
    assert source["coverage"] == {"bulk_density": 21, "dry_matter": 21, "dry_feed_rate": 15}
    assert source["start_date"] == "2009-02-17"
    assert source["end_date"] == "2015-11-02"
    rows = source["rows"]
    assert [r["source_date"] for r in rows] == sorted(r["source_date"] for r in rows)
    sample = next(r for r in rows if r["batch_id"] == "10019")
    assert sample["source_date"] == "2014-06-30"
    assert sample["values"] == {
        "bulk_density": 113.83,
        "dry_matter": 51,
        "dry_feed_rate": 97.97595192,
    }
    assert sample["raw"]["Average_Metso_Flowrate_DW_lbs/hr"] == "216"
    ambiguous = next(r for r in rows if r["batch_id"] == "10014")
    assert ambiguous["values"]["dry_matter"] is None
    assert ambiguous["raw"]["Average_DW_Raw_Biomass_from_Pile"] == "35-40%"
    assert len([r for r in rows if r["batch_id"] == "10031"]) == 2
    assert len({r["source_row"] for r in rows}) == 30
    assert parse_number("0") == 0
    for invalid in ("NA", "", "-1", "NaN", "inf", "35-40%"):
        assert parse_number(invalid) is None
    assert parse_number("1.01", 1) is None
    with pytest.raises(ValueError, match="required columns"):
        import_rows("date,value\n2020-01-01,1")


def test_replay_delivery_isolation_idempotency_and_drops(client):  # noqa: F811
    token, tenant = register(client, "replay@example.com", "Replay Mill")
    other, _ = register(client, "outsider@example.com", "Other Mill")
    headers = {"Authorization": f"Bearer {token}"}
    outside = {"Authorization": f"Bearer {other}"}
    root = "/api/v1/replay"
    assert client.get(f"{root}/dataset").status_code == 401
    assert client.get(f"{root}/sessions/latest", headers=headers).json() is None
    assert client.get(f"{root}/dataset", headers=headers).json()["total_rows"] == 30
    bad = client.post(
        f"{root}/sessions", headers=headers, json={"dry_matter_low": 70, "dry_matter_high": 50}
    )
    assert bad.status_code == 422
    created = client.post(
        f"{root}/sessions",
        headers=headers,
        json={"drop_every": 5, "dry_matter_low": 1, "dry_matter_high": 2},
    )
    assert created.status_code == 201
    session_id = created.json()["id"]
    url = f"{root}/sessions/{session_id}"
    assert client.get(url, headers=outside).status_code == 404
    assert (
        client.post(f"{url}/advance", headers=outside, json={"expected_position": 0}).status_code
        == 404
    )
    # Another member of the same mill cannot advance someone else's personal replay.
    set_membership("outsider@example.com", tenant, "operator")
    assert client.get(url, headers=outside).status_code == 404
    assert (
        client.post(f"{url}/advance", headers=headers, json={"expected_position": 1}).status_code
        == 409
    )
    first = client.post(f"{url}/advance", headers=headers, json={"expected_position": 0}).json()
    retry = client.post(f"{url}/advance", headers=headers, json={"expected_position": 0}).json()
    assert first == retry
    assert len(retry["events"]) == 1
    for position in range(1, 30):
        response = client.post(
            f"{url}/advance", headers=headers, json={"expected_position": position}
        )
        assert response.status_code == 200, response.text
    end = response.json()
    assert end["complete"] and end["position"] == 30
    assert end["received"] == 24 and end["dropped"] == 6
    assert all(v is None for v in end["events"][4]["values"].values())
    assert any(e["test_alert"] for e in end["events"])
    assert not any(e["test_alert"] for e in end["events"] if e["dropped"])
    assert (
        client.post(f"{url}/advance", headers=headers, json={"expected_position": 30}).json() == end
    )
    assert client.get(f"{root}/sessions/latest", headers=headers).json() == end
    # Historical data must never become mill telemetry or production records.
    assert client.get("/api/v1/process/view", headers=headers).json()["history"] == []
    assert client.get("/api/v1/production-records", headers=headers).json() == []
