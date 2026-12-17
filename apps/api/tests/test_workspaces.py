from uuid import uuid4

from test_auth_and_tenant_isolation import client, register  # noqa: F401

from millos_api.config import API_ROOT, Settings


def test_workspace_restore_and_idempotent_creation(client):  # noqa: F811
    token, tenant = register(client, "persistent@example.com", "Persistent mill")
    headers = {"Authorization": f"Bearer {token}"}
    url = "/api/v1/workspaces/me"
    assert client.get(url).status_code == 401
    original = client.get(url, headers=headers).json()["workspace"]
    assert original["id"] == str(tenant)
    for _ in range(3):
        assert client.post(url, headers=headers, json={"name": "Do not duplicate"}).json()[
            "workspace"
        ]["id"] == str(tenant)
    assert len(client.get("/api/v1/tenants", headers=headers).json()) == 1
    other, other_id = register(client, "outside-persist@example.com", "Other mill")
    assert client.get(url, headers={**headers, "X-Mill-ID": str(other_id)}).json()["workspace"][
        "id"
    ] == str(tenant)
    assert client.get(url, headers={"Authorization": f"Bearer {other}"}).json()["workspace"][
        "id"
    ] == str(other_id)


def test_sqlite_path_is_independent_of_launch_directory(tmp_path, monkeypatch):
    name = f"path-check-{uuid4().hex}.db"
    monkeypatch.chdir(tmp_path)
    settings = Settings(_env_file=None, database_url=f"sqlite:///./{name}")
    from sqlalchemy.engine import make_url

    assert make_url(settings.database_url).database == (API_ROOT / name).as_posix()
    import pytest

    with pytest.raises(ValueError, match="file-backed"):
        Settings(_env_file=None, database_url="sqlite:///:memory:")
