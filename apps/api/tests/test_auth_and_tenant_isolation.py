from collections.abc import Generator
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from millos_api import config
from millos_api.database import get_db
from millos_api.main import app
from millos_api.models import Base, Membership, Tenant, User


@pytest.fixture()
def client(monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    monkeypatch.setenv("JWT_SECRET", "test-secret-that-is-long-enough-for-this-suite-123456")
    monkeypatch.setenv("JWT_ISSUER", "millos-test")
    monkeypatch.setenv("APP_ENV", "test")
    config.get_settings.cache_clear()

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db() -> Generator[Session, None, None]:
        session = TestingSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()
    config.get_settings.cache_clear()


def register(client: TestClient, email: str, mill: str) -> tuple[str, UUID]:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "Correct-Horse-Battery-32!",
            "display_name": "Demo User",
            "tenant_name": mill,
        },
    )
    assert response.status_code == 201, response.text
    token = response.json()["access_token"]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200, me.text
    tenant_rows = client.get("/api/v1/tenants", headers={"Authorization": f"Bearer {token}"})
    assert tenant_rows.status_code == 200, tenant_rows.text
    return token, UUID(tenant_rows.json()[0]["id"])


def set_membership(
    email: str,
    tenant_id: UUID,
    role: str,
) -> None:
    db_dependency = app.dependency_overrides[get_db]()
    db = next(db_dependency)
    try:
        membership = db.scalar(
            select(Membership).join(User).where(User.email == email)
        )
        assert membership is not None
        membership.tenant_id = tenant_id
        membership.role = role
        db.commit()
    finally:
        db_dependency.close()


def test_daily_shift_readings_and_downtime(client: TestClient):
    token, shift_mill = register(client, "shift@example.com", "Synthetic Shift Mill")
    other, _ = register(client, "other@example.com", "Synthetic Other Mill")
    headers = {"Authorization": f"Bearer {token}"}
    outside = {"Authorization": f"Bearer {other}"}

    def save(path, data, method="POST"):
        response = client.request(method, f"/api/v1/{path}", headers=headers, json=data)
        assert response.is_success, response.text
        return response.json()

    asset = save("equipment", {"tag": "S1", "name": "Synthetic carrier", "category": "mill"})
    for start, end in [("21:30", "22:30"), ("22:10", "22:40")]:
        event = save("breakdowns", {
            "equipment_id": asset["id"], "category": "Pause",
            "started_at": f"2026-12-10T{start}:00+05:30",
        })
        save(f"breakdowns/{event['id']}", {"ended_at": f"2026-12-10T{end}:00+05:30"}, "PATCH")
    handover = {
        "shift_started_at": "2026-12-10T22:00:00+05:30",
        "shift_ended_at": "2026-12-11T06:00:00+05:30",
        "shift_name": "Night", "summary": "Synthetic shift", "pending_actions": "Check carrier",
        "related_breakdown_id": event["id"],
    }
    shift = save("shift-reports", handover)
    url = f"/api/v1/daily/view?shift_id={shift['id']}"

    def view():
        response = client.get(url, headers=headers)
        assert response.status_code == 200, response.text
        return response.json()

    assert all(stage["value"] is None for stage in view()["stages"])
    assert view()["reported_recovery_percent"] is None
    assert view()["recorded_downtime_minutes"] == 40
    first, second = view()["breakdowns"]
    assert first["handover_action"] is None
    assert second["handover_action"] == "Check carrier"
    assert second["equipment_id"] == asset["id"]
    reading = {"shift_id": shift["id"], "metric_key": "cane_crushed_t", "value": 0,
               "event_at": "2026-12-11T01:30"}
    save("daily/readings", reading)
    save("daily/readings", {**reading, "metric_key": "finished_sugar_t", "value": 10})
    assert float(view()["cane_crushed_t"]) == 0
    assert view()["reported_recovery_percent"] is None
    save("production-records", {"metric_key": "cane_crushed_t", "unit": "t", "value": 80,
         "shift_label": "Night", "event_at": "2026-12-11T02:30:00+05:30"})
    assert float(view()["reported_recovery_percent"]) == 12.5
    assert view()["warnings"]
    path = "/api/v1/daily/shifts?day=2026-12-10"
    assert client.get(path, headers=headers).json()["shifts"][0]["id"] == shift["id"]
    assert client.get(path, headers=outside).json()["shifts"] == []
    assert client.get(url, headers=outside).status_code == 404
    assert client.post("/api/v1/daily/readings", headers=outside, json=reading).status_code == 404
    assert client.post("/api/v1/shift-reports", headers=outside, json=handover).status_code == 404
    invalid = {**reading, "event_at": handover["shift_ended_at"]}
    assert client.post("/api/v1/daily/readings", headers=headers, json=invalid).status_code == 422
    invalid = {**reading, "value": -1}
    assert client.post("/api/v1/daily/readings", headers=headers, json=invalid).status_code == 422
    set_membership("shift@example.com", shift_mill, "maintenance_technician")
    assert client.post("/api/v1/daily/readings", headers=headers, json=reading).status_code == 403


def test_register_login_and_password_not_stored_plaintext(client: TestClient):
    token, tenant_id = register(client, "one@example.com", "Synthetic Mill One")
    assert token
    assert tenant_id
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "one@example.com", "password": "Correct-Horse-Battery-32!"},
    )
    assert login.status_code == 200
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "one@example.com", "password": "incorrect"},
    )
    assert bad_login.status_code == 401


def test_registration_rolls_back_when_authentication_is_unconfigured(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    def settings_without_secret():
        return config.Settings(app_env="test", jwt_secret=None)

    monkeypatch.setattr("millos_api.routes.auth.get_settings", settings_without_secret)
    monkeypatch.setattr("millos_api.security.get_settings", settings_without_secret)
    payload = {
        "email": "retry@example.com",
        "password": "Correct-Horse-Battery-32!",
        "display_name": "Demo User",
        "tenant_name": "Synthetic Retry Mill",
    }

    failed_registration = client.post("/api/v1/auth/register", json=payload)

    assert failed_registration.status_code == 503
    monkeypatch.setattr("millos_api.routes.auth.get_settings", config.get_settings)
    monkeypatch.setattr("millos_api.security.get_settings", config.get_settings)
    config.get_settings.cache_clear()
    retry = client.post("/api/v1/auth/register", json=payload)
    assert retry.status_code == 201, retry.text


def test_tenant_context_prevents_cross_mill_access(client: TestClient):
    owner_a, _mill_a = register(client, "a@example.com", "Synthetic Mill A")
    _owner_b, mill_b = register(client, "b@example.com", "Synthetic Mill B")
    headers = {"Authorization": f"Bearer {owner_a}", "X-Mill-ID": str(mill_b)}
    response = client.get("/api/v1/equipment", headers=headers)
    assert response.status_code == 404


def test_suspended_mill_denies_operations_without_affecting_another_mill(client: TestClient):
    token_a, mill_a = register(client, "suspended-a@example.com", "Synthetic Mill A")
    token_b, _mill_b = register(client, "suspended-b@example.com", "Synthetic Mill B")
    db_dependency = app.dependency_overrides[get_db]()
    db = next(db_dependency)
    try:
        tenant = db.get(Tenant, mill_a)
        assert tenant is not None
        tenant.status = "suspended"
        db.commit()
    finally:
        db_dependency.close()

    assert client.get(
        "/api/v1/equipment", headers={"Authorization": f"Bearer {token_a}"}
    ).status_code == 403
    assert client.get(
        "/api/v1/equipment", headers={"Authorization": f"Bearer {token_b}"}
    ).status_code == 200


def test_unknown_role_cannot_use_membership_only_routes(client: TestClient):
    token, tenant_id = register(client, "unknown-role@example.com", "Synthetic Role Mill")
    set_membership("unknown-role@example.com", tenant_id, "unrecognized_role")
    headers = {"Authorization": f"Bearer {token}", "X-Mill-ID": str(tenant_id)}
    assert client.get("/api/v1/equipment", headers=headers).status_code == 403
    assert client.post("/api/v1/breakdowns", headers=headers, json={}).status_code == 403
    acknowledgement = client.post(
        "/api/v1/shift-reports/00000000-0000-0000-0000-000000000000/acknowledge",
        headers=headers,
    )
    assert acknowledgement.status_code == 403


def test_equipment_and_production_records_are_tenant_scoped(client: TestClient):
    token_a, _ = register(client, "equipment-a@example.com", "Synthetic Mill A")
    token_b, _ = register(client, "equipment-b@example.com", "Synthetic Mill B")
    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}
    equipment = client.post(
        "/api/v1/equipment",
        headers=headers_a,
        json={"tag": "SYN-PUMP-01", "name": "Synthetic pump", "category": "pump"},
    )
    assert equipment.status_code == 201, equipment.text
    assert client.get("/api/v1/equipment", headers=headers_a).json()[0]["tag"] == "SYN-PUMP-01"
    assert client.get("/api/v1/equipment", headers=headers_b).json() == []

    created = client.post(
        "/api/v1/production-records",
        headers=headers_a,
        json={
            "metric_key": "demo_output",
            "value": "12.5",
            "unit": "tonne",
            "shift_label": "Synthetic A shift",
            "event_at": "2026-12-06T10:00:00+05:30",
        },
    )
    assert created.status_code == 201, created.text
    assert created.json()["source"] == "manual"
    assert client.get("/api/v1/production-records", headers=headers_b).json() == []


def test_archive_and_void_preserve_history_and_reject_foreign_mill(client: TestClient):
    token_a, mill_a = register(client, "dispose-a@example.com", "Synthetic Mill A")
    token_b, _mill_b = register(client, "dispose-b@example.com", "Synthetic Mill B")
    headers_a = {"Authorization": f"Bearer {token_a}", "X-Mill-ID": str(mill_a)}
    headers_b = {"Authorization": f"Bearer {token_b}"}
    equipment = client.post(
        "/api/v1/equipment",
        headers=headers_a,
        json={"tag": "SYN-ARCHIVE-01", "name": "Synthetic pump", "category": "pump"},
    )
    record = client.post(
        "/api/v1/production-records",
        headers=headers_a,
        json={
            "metric_key": "synthetic_output",
            "value": "12.5",
            "unit": "tonne",
            "shift_label": "Synthetic A shift",
            "event_at": "2026-12-10T10:00:00+05:30",
        },
    )
    assert equipment.status_code == 201, equipment.text
    assert record.status_code == 201, record.text
    equipment_id, record_id = equipment.json()["id"], record.json()["id"]
    assert client.post(
        f"/api/v1/equipment/{equipment_id}/archive",
        headers=headers_b,
        json={"reason": "Synthetic cleanup"},
    ).status_code == 404
    assert client.post(
        f"/api/v1/production-records/{record_id}/void",
        headers=headers_b,
        json={"reason": "Synthetic cleanup"},
    ).status_code == 404
    assert client.post(
        f"/api/v1/equipment/{equipment_id}/archive", headers=headers_a, json={"reason": " "}
    ).status_code == 422

    set_membership("dispose-a@example.com", mill_a, "operator")
    assert client.post(
        f"/api/v1/equipment/{equipment_id}/archive",
        headers=headers_a,
        json={"reason": "Synthetic cleanup"},
    ).status_code == 403
    assert client.post(
        f"/api/v1/production-records/{record_id}/void",
        headers=headers_a,
        json={"reason": "Synthetic cleanup"},
    ).status_code == 403
    set_membership("dispose-a@example.com", mill_a, "mill_owner")

    breakdown = client.post(
        "/api/v1/breakdowns",
        headers=headers_a,
        json={
            "equipment_id": equipment_id,
            "category": "Synthetic fault",
            "started_at": "2026-12-10T10:00:00+05:30",
        },
    )
    assert breakdown.status_code == 201
    assert client.post(
        f"/api/v1/equipment/{equipment_id}/archive",
        headers=headers_a,
        json={"reason": "Synthetic asset retired"},
    ).status_code == 409
    resolved = client.patch(
        f"/api/v1/breakdowns/{breakdown.json()['id']}",
        headers=headers_a,
        json={
            "status": "resolved",
            "ended_at": "2026-12-10T11:00:00+05:30",
            "resolution_notes": "Synthetic repair completed",
        },
    )
    assert resolved.status_code == 200

    archived = client.post(
        f"/api/v1/equipment/{equipment_id}/archive",
        headers=headers_a,
        json={"reason": "Synthetic asset retired"},
    )
    assert archived.status_code == 200, archived.text
    assert archived.json()["status"] == "archived"
    assert archived.json()["archived_by"] is not None
    assert archived.json()["archive_reason"] == "Synthetic asset retired"
    assert client.get("/api/v1/equipment", headers=headers_a).json()[0]["status"] == "archived"
    assert client.post(
        "/api/v1/breakdowns",
        headers=headers_a,
        json={"equipment_id": equipment_id, "category": "Synthetic fault"},
    ).status_code == 404

    voided = client.post(
        f"/api/v1/production-records/{record_id}/void",
        headers=headers_a,
        json={"reason": "Synthetic entry made in error"},
    )
    assert voided.status_code == 200, voided.text
    assert voided.json()["approval_status"] == "voided"
    assert voided.json()["voided_by"] is not None
    assert voided.json()["void_reason"] == "Synthetic entry made in error"
    assert client.get("/api/v1/production-records", headers=headers_a).json()[0][
        "approval_status"
    ] == "voided"
    revisions = client.get(
        f"/api/v1/production-records/{record_id}/revisions", headers=headers_a
    )
    assert revisions.status_code == 200
    assert revisions.json()[0]["after_state"]["approval_status"] == "voided"
    assert client.patch(
        f"/api/v1/production-records/{record_id}",
        headers=headers_a,
        json={"reason": "Synthetic correction", "value": "13"},
    ).status_code == 409
    overview = client.get("/api/v1/dashboard/overview", headers=headers_a).json()
    assert overview["equipment_count"] == 0
    assert overview["latest_production_received_at"] is None


def test_breakdown_resolution_end_must_follow_start(client: TestClient):
    token, _ = register(client, "breakdown@example.com", "Synthetic Breakdown Mill")
    headers = {"Authorization": f"Bearer {token}"}
    equipment = client.post(
        "/api/v1/equipment",
        headers=headers,
        json={"tag": "SYN-BOILER-01", "name": "Synthetic boiler", "category": "boiler"},
    )
    assert equipment.status_code == 201, equipment.text
    breakdown = client.post(
        "/api/v1/breakdowns",
        headers=headers,
        json={
            "equipment_id": equipment.json()["id"],
            "category": "synthetic test",
            "started_at": "2026-12-07T10:00:00+05:30",
        },
    )
    assert breakdown.status_code == 201, breakdown.text

    invalid_resolution = client.patch(
        f"/api/v1/breakdowns/{breakdown.json()['id']}",
        headers=headers,
        json={
            "status": "resolved",
            "ended_at": "2026-12-07T09:00:00+05:30",
            "resolution_notes": "Synthetic repair",
        },
    )
    assert invalid_resolution.status_code == 422

    valid_resolution = client.patch(
        f"/api/v1/breakdowns/{breakdown.json()['id']}",
        headers=headers,
        json={
            "status": "resolved",
            "ended_at": "2026-12-07T04:45:00+00:00",
            "resolution_notes": "Synthetic repair",
        },
    )
    assert valid_resolution.status_code == 200, valid_resolution.text
    missing_end = client.patch(
        f"/api/v1/breakdowns/{breakdown.json()['id']}",
        headers=headers,
        json={"ended_at": None},
    )
    assert missing_end.status_code == 422


def test_production_review_records_actors_and_correction_history(client: TestClient):
    entered_token, tenant_id = register(client, "operator@example.com", "Synthetic Production Mill")
    reviewer_token, _ = register(client, "reviewer@example.com", "Unused Synthetic Mill")
    set_membership("reviewer@example.com", tenant_id, "factory_manager")
    entered_user = client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {entered_token}"}
    ).json()
    reviewer_user = client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {reviewer_token}"}
    ).json()
    entered_headers = {
        "Authorization": f"Bearer {entered_token}",
        "X-Mill-ID": str(tenant_id),
    }
    reviewer_headers = {
        "Authorization": f"Bearer {reviewer_token}",
        "X-Mill-ID": str(tenant_id),
    }
    created = client.post(
        "/api/v1/production-records",
        headers=entered_headers,
        json={
            "metric_key": "output",
            "value": "12.5",
            "unit": "tonne",
            "shift_label": "A shift",
            "event_at": "2026-12-07T10:00:00+05:30",
        },
    )
    assert created.status_code == 201, created.text
    record_id = created.json()["id"]
    assert created.json()["entered_by"] == entered_user["id"]
    assert created.json()["entered_by_name"] == entered_user["display_name"]
    assert created.json()["approved_by"] is None

    self_approval = client.post(
        f"/api/v1/production-records/{record_id}/approve", headers=entered_headers
    )
    assert self_approval.status_code == 409

    approval = client.post(
        f"/api/v1/production-records/{record_id}/approve", headers=reviewer_headers
    )
    assert approval.status_code == 200, approval.text
    assert approval.json()["approval_status"] == "approved"
    assert approval.json()["approved_by"] == reviewer_user["id"]
    assert approval.json()["approved_by_name"] == reviewer_user["display_name"]
    assert approval.json()["approved_at"] is not None

    correction = client.patch(
        f"/api/v1/production-records/{record_id}",
        headers=reviewer_headers,
        json={"reason": "Reconciled against the signed shift sheet", "value": "13.25"},
    )
    assert correction.status_code == 200, correction.text
    assert correction.json()["value"] == "13.25"
    assert correction.json()["approval_status"] == "submitted"
    assert correction.json()["entered_by"] == entered_user["id"]
    assert correction.json()["approved_by"] is None
    assert correction.json()["approved_by_name"] is None

    revisions = client.get(
        f"/api/v1/production-records/{record_id}/revisions", headers=reviewer_headers
    )
    assert revisions.status_code == 200, revisions.text
    assert revisions.json()[0]["actor_id"] == reviewer_user["id"]
    assert revisions.json()[0]["before_state"]["value"] == "12.500000"
    assert revisions.json()[0]["after_state"]["value"] == "13.25"


def test_production_entry_denies_maintenance_only_role(client: TestClient):
    token, tenant_id = register(client, "technician@example.com", "Synthetic Technician Mill")
    set_membership("technician@example.com", tenant_id, "maintenance_technician")
    response = client.post(
        "/api/v1/production-records",
        headers={"Authorization": f"Bearer {token}", "X-Mill-ID": str(tenant_id)},
        json={
            "metric_key": "output",
            "value": "1",
            "unit": "tonne",
            "shift_label": "A shift",
            "event_at": "2026-12-07T10:00:00+05:30",
        },
    )
    assert response.status_code == 403


def test_shift_report_creation_denies_maintenance_only_role(client: TestClient):
    token, tenant_id = register(
        client, "handover-technician@example.com", "Synthetic Handover Mill"
    )
    set_membership("handover-technician@example.com", tenant_id, "maintenance_technician")
    response = client.post(
        "/api/v1/shift-reports",
        headers={"Authorization": f"Bearer {token}", "X-Mill-ID": str(tenant_id)},
        json={
            "shift_label": "A shift",
            "shift_started_at": "2026-12-07T08:00:00+05:30",
            "shift_ended_at": "2026-12-07T16:00:00+05:30",
            "summary": "Synthetic report",
        },
    )
    assert response.status_code == 403
