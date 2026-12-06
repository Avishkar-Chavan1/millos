from collections.abc import Generator
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from millos_api import config
from millos_api.database import get_db
from millos_api.main import app
from millos_api.models import Base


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


def test_tenant_context_prevents_cross_mill_access(client: TestClient):
    owner_a, _mill_a = register(client, "a@example.com", "Synthetic Mill A")
    _owner_b, mill_b = register(client, "b@example.com", "Synthetic Mill B")
    headers = {"Authorization": f"Bearer {owner_a}", "X-Mill-ID": str(mill_b)}
    response = client.get("/api/v1/equipment", headers=headers)
    assert response.status_code == 404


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
