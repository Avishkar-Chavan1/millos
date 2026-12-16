"""Optional complete OPC UA -> worker -> HTTP API -> process view test."""

import asyncio
import os
import socket
from uuid import uuid4

import httpx
import pytest
from asyncua import Server, ua

from millos_gateway.worker import run


@pytest.mark.skipif(
    not os.getenv("MILLOS_GATEWAY_TEST_API"), reason="Requires a running migrated test API"
)
def test_complete_pipeline(tmp_path, monkeypatch):
    api = os.environ["MILLOS_GATEWAY_TEST_API"]
    with httpx.Client(base_url=api, timeout=30) as http:
        account = http.post(
            "/api/v1/auth/register",
            json={
                "email": f"gateway-pipeline-{uuid4().hex}@example.com",
                "password": "Synthetic-Gateway-Test-Password-32!",
                "display_name": "Gateway integration test",
                "tenant_name": "Synthetic OPC UA test mill",
            },
        )
        account.raise_for_status()
        headers = {"Authorization": f"Bearer {account.json()['access_token']}"}
        device = http.post(
            "/api/v1/connections/gateways",
            headers=headers,
            json={"name": "Local test", "mode": "test", "metric_keys": ["cane_rate"]},
        )
        device.raise_for_status()
        credential = device.json()
        monkeypatch.setenv("MILLOS_GATEWAY_TOKEN", credential["token"])

        async def scenario():
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
            server = Server()
            await server.init()
            endpoint = f"opc.tcp://127.0.0.1:{port}/"
            server.set_endpoint(endpoint)
            server.set_security_policy([ua.SecurityPolicyType.NoSecurity])
            ns = await server.register_namespace("urn:millos:pipeline")
            await server.nodes.objects.add_variable(ua.NodeId("cane", ns), "Cane", 252000.0)
            config = {
                "api_url": api,
                "tenant_id": credential["tenant_id"],
                "mode": "test",
                "endpoint": endpoint,
                "outbox": str(tmp_path / "outbox.db"),
                "tags": [
                    {
                        "node_id": f"ns={ns};s=cane",
                        "metric_key": "cane_rate",
                        "unit": "t/h",
                        "scale": 0.001,
                    }
                ],
            }
            async with server:
                assert await run(config, once=True) == 0

        asyncio.run(scenario())
        view = http.get("/api/v1/process/view?mode=test", headers=headers)
        view.raise_for_status()
        assert view.json()["latest"]["values"]["cane_rate"] == 252
        assert view.json()["statuses"]["cane_rate"]["quality"] == "good"
        assert http.get("/api/v1/process/view", headers=headers).json()["history"] == []
        assert http.post(
            f"/api/v1/connections/gateways/{credential['id']}/revoke", headers=headers
        ).is_success
