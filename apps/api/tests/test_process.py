from datetime import UTC, datetime, timedelta

import pytest
from test_auth_and_tenant_isolation import client, register, set_membership  # noqa: F401

from millos_api.routes.process import balances, ratio, simulated


def test_calculation_basis_and_missing_inputs():
    assert ratio(27, 250) == 10.8
    assert ratio(0, 0) is None
    assert all(v is None for v in balances({}).values())
    sample = simulated(datetime(2026, 12, 1, tzinfo=UTC))
    result = balances(sample)
    assert result["mass_residual_tph"] == pytest.approx(0, abs=0.002)
    assert result["recovery_percent"] == pytest.approx(10.8, abs=0.001)
    assert balances({"steam_rate": 110})["steam_duty_mw"] == 67.222
    assert balances({"power_generated": 8, "power_used": 10})["power_export_mw"] == -2
    energy = balances(
        {
            "fuel_rate": 36,
            "fuel_lhv": 7500,
            "boiler_steam": 72,
            "steam_enthalpy": 3200,
            "feedwater_enthalpy": 700,
        }
    )
    assert energy["fuel_input_mw"] == 75
    assert energy["boiler_useful_mw"] == 50
    assert energy["boiler_loss_mw"] == 25
    for hour in range(720):
        v = simulated(datetime(2026, 12, 1, tzinfo=UTC) + timedelta(hours=hour))
        assert balances(v)["mass_residual_tph"] == pytest.approx(0, abs=0.002)


def test_process_modes_targets_and_tenants(client):  # noqa: F811
    token, tenant = register(client, "process-a@example.com", "Process A")
    other, other_tenant = register(client, "process-b@example.com", "Process B")
    headers = {"Authorization": f"Bearer {token}", "X-Mill-ID": str(tenant)}
    other_headers = {"Authorization": f"Bearer {other}"}
    path = "/api/v1/process"
    assert client.get(f"{path}/view").status_code == 401
    assert (
        client.get(f"{path}/view", headers={**headers, "X-Mill-ID": str(other_tenant)}).status_code
        == 404
    )
    assert client.get(f"{path}/view", headers=headers).json()["history"] == []
    demo = client.get(f"{path}/view?mode=simulation", headers=headers).json()
    assert len(demo["history"]) == 720
    assert demo["mode"] == "simulation"
    payload = {"mode": "simulation", "metric_key": "cane_rate", "low": 1, "high": 2}
    assert client.post(f"{path}/targets", headers=headers, json=payload).status_code == 200
    demo = client.get(f"{path}/view?mode=simulation", headers=headers).json()
    assert any(a["key"] == "cane_rate" for a in demo["alerts"])
    assert float(demo["metrics"][0]["high"]) == 2
    assert (
        client.get(f"{path}/view?mode=simulation", headers=other_headers).json()["metrics"][0][
            "high"
        ]
        == 280
    )
    assert client.get(f"{path}/view", headers=headers).json()["metrics"][0]["high"] == 280
    assert (
        client.post(f"{path}/targets", headers=headers, json={**payload, "high": 0}).status_code
        == 422
    )
    assert (
        client.post(
            f"{path}/targets", headers=headers, json={**payload, "metric_key": "bogus"}
        ).status_code
        == 422
    )
    assert client.get(f"{path}/view?days=31", headers=headers).status_code == 422
    assert client.get(f"{path}/view?mode=bogus", headers=headers).status_code == 422
    set_membership("process-a@example.com", tenant, "operator")
    assert client.post(f"{path}/targets", headers=headers, json=payload).status_code == 403


def test_recorded_samples_units_and_balance_alignment(client):  # noqa: F811
    token, _ = register(client, "readings@example.com", "Readings")
    headers = {"Authorization": f"Bearer {token}"}
    event = (datetime.now(UTC) - timedelta(hours=3)).isoformat()
    for key, value, unit in [
        ("cane_rate", 250, "t/h"),
        ("sugar_rate", 27, "t/h"),
        ("steam_rate", 110, "kg/h"),
    ]:
        response = client.post(
            "/api/v1/production-records",
            headers=headers,
            json={
                "metric_key": key,
                "value": value,
                "unit": unit,
                "event_at": event,
                "shift_label": "A",
            },
        )
        assert response.status_code == 201, response.text
    view = client.get("/api/v1/process/view", headers=headers).json()
    assert view["stale"] is True
    assert view["rejected"] == 1
    assert view["balances"]["recovery_percent"] is None  # Stale inputs cannot yield a live balance.
    assert view["balances"]["steam_percent_cane"] is None
    assert len(view["history"]) == 1
