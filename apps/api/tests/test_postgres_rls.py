import os
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from millos_api import config
from millos_api.database import get_db
from millos_api.main import app


@pytest.mark.skipif(
    not os.getenv("MILLOS_PG_TEST_URL"),
    reason="Set MILLOS_PG_TEST_URL to a non-owner PostgreSQL app role after applying migrations",
)
def test_rls_filters_unscoped_equipment_query_by_tenant():
    """Prove PostgreSQL RLS applies even when the SQL query has no tenant WHERE clause."""
    engine = create_engine(os.environ["MILLOS_PG_TEST_URL"])
    tenant_a, tenant_b = uuid4(), uuid4()
    equipment_a, equipment_b = uuid4(), uuid4()
    now = datetime.now(UTC)
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            connection.execute(text("SELECT set_config('millos.bootstrap', 'true', true)"))
            for tenant_id, name in (
                (tenant_a, "Synthetic RLS Mill A"),
                (tenant_b, "Synthetic RLS Mill B"),
            ):
                connection.execute(
                    text(
                        "INSERT INTO tenants (id, name, timezone, status, created_at) "
                        "VALUES (:id, :name, 'Asia/Kolkata', 'active', :created_at)"
                    ),
                    {"id": tenant_id, "name": name, "created_at": now},
                )
            connection.execute(text("SELECT set_config('millos.bootstrap', 'false', true)"))
            for tenant_id, equipment_id, tag in (
                (tenant_a, equipment_a, "SYN-TEST-A"),
                (tenant_b, equipment_b, "SYN-TEST-B"),
            ):
                connection.execute(
                    text("SELECT set_config('millos.tenant_id', :tenant_id, true)"),
                    {"tenant_id": str(tenant_id)},
                )
                connection.execute(
                    text(
                        "INSERT INTO equipment (id, tenant_id, tag, name, category, status, "
                        "created_at) "
                        "VALUES (:id, :tenant_id, :tag, :name, 'test', 'operational', :created_at)"
                    ),
                    {
                        "id": equipment_id,
                        "tenant_id": tenant_id,
                        "tag": tag,
                        "name": "Synthetic RLS test equipment",
                        "created_at": now,
                    },
                )

            connection.execute(
                text("SELECT set_config('millos.tenant_id', :tenant_id, true)"),
                {"tenant_id": str(tenant_a)},
            )
            rows_a = connection.execute(text("SELECT id FROM equipment")).scalars().all()
            assert rows_a == [equipment_a]

            connection.execute(
                text("SELECT set_config('millos.tenant_id', :tenant_id, true)"),
                {"tenant_id": str(tenant_b)},
            )
            rows_b = connection.execute(text("SELECT id FROM equipment")).scalars().all()
            assert rows_b == [equipment_b]

            connection.execute(text("SELECT set_config('millos.tenant_id', '', true)"))
            assert connection.execute(text("SELECT id FROM equipment")).scalars().all() == []
        finally:
            transaction.rollback()
    engine.dispose()


@pytest.mark.skipif(
    not os.getenv("MILLOS_PG_TEST_URL") or not os.getenv("MILLOS_PG_ADMIN_TEST_URL"),
    reason="Set non-owner and admin PostgreSQL URLs to test the API under RLS",
)
def test_api_auth_and_equipment_work_under_postgres_rls(monkeypatch: pytest.MonkeyPatch):
    """Exercise signup, membership lookup and tenant-owned writes through the restricted DB role."""
    app_url = os.environ["MILLOS_PG_TEST_URL"]
    admin_url = os.environ["MILLOS_PG_ADMIN_TEST_URL"]
    monkeypatch.setenv("JWT_SECRET", "postgres-rls-test-secret-long-enough-123456789")
    monkeypatch.setenv("JWT_ISSUER", "millos-pg-test")
    monkeypatch.setenv("APP_ENV", "test")
    config.get_settings.cache_clear()
    engine = create_engine(app_url, pool_pre_ping=True)
    test_sessions = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    emails = [f"rls-{uuid4().hex}@example.com" for _ in range(3)]
    tenant_ids: list[str] = []

    def override_get_db():
        session = test_sessions()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            registrations = []
            for index, email in enumerate(emails):
                result = client.post(
                    "/api/v1/auth/register",
                    json={
                        "email": email,
                        "password": "Correct-Horse-Battery-32!",
                        "display_name": "Synthetic RLS User",
                        "tenant_name": f"Synthetic RLS Mill {index}-{uuid4().hex[:8]}",
                    },
                )
                assert result.status_code == 201, result.text
                token = result.json()["access_token"]
                tenant_result = client.get(
                    "/api/v1/tenants", headers={"Authorization": f"Bearer {token}"}
                )
                assert tenant_result.status_code == 200, tenant_result.text
                tenant_id = tenant_result.json()[0]["id"]
                tenant_ids.append(tenant_id)
                registrations.append((token, tenant_id))

            token_a, tenant_a = registrations[0]
            token_b, tenant_b = registrations[1]
            manager_token, manager_original_tenant = registrations[2]
            manager_user = client.get(
                "/api/v1/auth/me", headers={"Authorization": f"Bearer {manager_token}"}
            ).json()
            with create_engine(admin_url).begin() as admin:
                admin.execute(
                    text(
                        "UPDATE tenant_memberships SET tenant_id = :tenant_id, "
                        "role = 'factory_manager' WHERE user_id = :user_id "
                        "AND tenant_id = :original_tenant"
                    ),
                    {
                        "tenant_id": tenant_a,
                        "user_id": manager_user["id"],
                        "original_tenant": manager_original_tenant,
                    },
                )
            own_headers = {"Authorization": f"Bearer {token_a}", "X-Mill-ID": tenant_a}
            manager_headers = {
                "Authorization": f"Bearer {manager_token}",
                "X-Mill-ID": tenant_a,
            }
            equipment_result = client.post(
                "/api/v1/equipment",
                headers=own_headers,
                json={
                    "tag": f"SYN-{uuid4().hex[:10]}",
                    "name": "Synthetic test asset",
                    "category": "test",
                },
            )
            assert equipment_result.status_code == 201, equipment_result.text
            assert len(client.get("/api/v1/equipment", headers=own_headers).json()) == 1
            user_a = client.get(
                "/api/v1/auth/me", headers={"Authorization": f"Bearer {token_a}"}
            ).json()
            production_result = client.post(
                "/api/v1/production-records",
                headers=own_headers,
                json={
                    "metric_key": "synthetic_output",
                    "value": "12.5",
                    "unit": "tonne",
                    "shift_label": "Synthetic A shift",
                    "event_at": "2026-12-07T10:00:00+05:30",
                },
            )
            assert production_result.status_code == 201, production_result.text
            production_id = production_result.json()["id"]
            assert production_result.json()["entered_by"] == user_a["id"]
            assert (
                client.post(
                    f"/api/v1/production-records/{production_id}/approve",
                    headers=own_headers,
                ).status_code
                == 409
            )
            approval = client.post(
                f"/api/v1/production-records/{production_id}/approve",
                headers=manager_headers,
            )
            assert approval.status_code == 200, approval.text
            assert approval.json()["approved_by"] == manager_user["id"]
            correction = client.patch(
                f"/api/v1/production-records/{production_id}",
                headers=manager_headers,
                json={
                    "reason": "Synthetic shift reconciliation",
                    "value": "13.25",
                },
            )
            assert correction.status_code == 200, correction.text
            assert correction.json()["approval_status"] == "submitted"
            revisions = client.get(
                f"/api/v1/production-records/{production_id}/revisions",
                headers=manager_headers,
            )
            assert revisions.status_code == 200, revisions.text
            assert revisions.json()[0]["actor_id"] == manager_user["id"]
            breakdown_result = client.post(
                "/api/v1/breakdowns",
                headers=own_headers,
                json={
                    "equipment_id": equipment_result.json()["id"],
                    "category": "synthetic test",
                    "started_at": "2026-12-07T10:00:00+05:30",
                },
            )
            assert breakdown_result.status_code == 201, breakdown_result.text
            breakdown_id = breakdown_result.json()["id"]
            resolved_breakdown = client.patch(
                f"/api/v1/breakdowns/{breakdown_id}",
                headers=own_headers,
                json={
                    "assigned_to": user_a["id"],
                    "status": "resolved",
                    "ended_at": "2026-12-07T11:00:00+05:30",
                    "resolution_notes": "Synthetic repair completed",
                },
            )
            assert resolved_breakdown.status_code == 200, resolved_breakdown.text
            handover_result = client.post(
                "/api/v1/shift-reports",
                headers=own_headers,
                json={
                    "shift_name": "Synthetic A shift",
                    "shift_started_at": "2026-12-07T06:00:00+05:30",
                    "shift_ended_at": "2026-12-07T14:00:00+05:30",
                    "summary": "Synthetic handover",
                    "pending_actions": "Synthetic follow-up",
                },
            )
            assert handover_result.status_code == 201, handover_result.text
            handover_id = handover_result.json()["id"]
            acknowledged = client.post(
                f"/api/v1/shift-reports/{handover_id}/acknowledge", headers=own_headers
            )
            assert acknowledged.status_code == 200, acknowledged.text
            dashboard = client.get("/api/v1/dashboard/overview", headers=own_headers)
            assert dashboard.status_code == 200, dashboard.text
            assert dashboard.json()["equipment_count"] == 1
            assert dashboard.json()["open_breakdowns"] == 0

            foreign_headers = {"Authorization": f"Bearer {token_a}", "X-Mill-ID": tenant_b}
            assert client.get("/api/v1/equipment", headers=foreign_headers).status_code == 404
            own_b_headers = {"Authorization": f"Bearer {token_b}", "X-Mill-ID": tenant_b}
            assert (
                client.get("/api/v1/equipment", headers=own_b_headers).json() == []
            )
            assert client.get("/api/v1/production-records", headers=own_b_headers).json() == []
            assert (
                client.post(
                    f"/api/v1/production-records/{production_id}/approve",
                    headers=own_b_headers,
                ).status_code
                == 404
            )
            assert (
                client.get(
                    f"/api/v1/production-records/{production_id}/revisions",
                    headers=own_b_headers,
                ).status_code
                == 404
            )
            assert client.get("/api/v1/breakdowns", headers=own_b_headers).json() == []
            assert client.get("/api/v1/shift-reports", headers=own_b_headers).json() == []
            assert (
                client.post(
                    f"/api/v1/shift-reports/{handover_id}/acknowledge", headers=own_b_headers
                ).status_code
                == 404
            )
            assert (
                client.patch(
                    f"/api/v1/breakdowns/{breakdown_id}",
                    headers=own_b_headers,
                    json={"status": "resolved"},
                ).status_code
                == 404
            )
            assert client.post(
                f"/api/v1/equipment/{equipment_result.json()['id']}/archive",
                headers=own_b_headers,
                json={"reason": "Foreign synthetic archive"},
            ).status_code == 404
            assert client.post(
                f"/api/v1/production-records/{production_id}/void",
                headers=own_b_headers,
                json={"reason": "Foreign synthetic void"},
            ).status_code == 404
            archived = client.post(
                f"/api/v1/equipment/{equipment_result.json()['id']}/archive",
                headers=own_headers,
                json={"reason": "Synthetic asset retired"},
            )
            assert archived.status_code == 200, archived.text
            voided = client.post(
                f"/api/v1/production-records/{production_id}/void",
                headers=manager_headers,
                json={"reason": "Synthetic record invalid"},
            )
            assert voided.status_code == 200, voided.text
            assert voided.json()["approval_status"] == "voided"
            after_disposition = client.get("/api/v1/dashboard/overview", headers=own_headers)
            assert after_disposition.json()["equipment_count"] == 0
            assert after_disposition.json()["latest_production_received_at"] is None
    finally:
        app.dependency_overrides.pop(get_db, None)
        config.get_settings.cache_clear()
        with create_engine(admin_url).begin() as admin:
            for tenant_id in tenant_ids:
                admin.execute(
                    text("DELETE FROM tenants WHERE id = :tenant_id"), {"tenant_id": tenant_id}
                )
            for email in emails:
                admin.execute(text("DELETE FROM users WHERE email = :email"), {"email": email})
        engine.dispose()
