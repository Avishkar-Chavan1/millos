import asyncio
import json
import socket
from datetime import UTC, datetime

import httpx
import pytest
from asyncua import Client, Server, ua

from millos_gateway.worker import Outbox, collect, deliver, validate_config


def config():
    return {
        "api_url": "http://localhost:8000",
        "endpoint": "opc.tcp://127.0.0.1:4840/",
        "mode": "test",
        "tags": [
            {"node_id": "ns=2;s=cane", "metric_key": "cane_rate", "unit": "t/h", "scale": 0.001}
        ],
    }


def test_secure_defaults():
    validate_config(config())
    for change in (
        {"mode": "recorded"},
        {"endpoint": "opc.tcp://192.168.1.10:4840"},
        {"api_url": "http://example.com"},
        {"interval_seconds": 0},
    ):
        with pytest.raises(ValueError):
            validate_config({**config(), **change})


def test_outbox_restart_and_network_retry(tmp_path):
    async def scenario():
        path = str(tmp_path / "queue.db")
        box = Outbox(path, "device-a", capacity=1)
        payload = {"mode": "test", "readings": [{"event_at": datetime.now(UTC).isoformat()}]}
        box.add(payload)
        with pytest.raises(RuntimeError):
            box.add(payload)
        box.db.close()
        box = Outbox(path, "device-a")
        attempts = []

        def transport(request):
            attempts.append(json.loads(request.content))
            return httpx.Response(503 if len(attempts) == 1 else 200, json={})

        async with httpx.AsyncClient(transport=httpx.MockTransport(transport)) as http:
            with pytest.raises(httpx.HTTPStatusError):
                await deliver(http, box, "http://localhost", {})
            assert box.count() == 1
            await deliver(http, box, "http://localhost", {})
            assert box.count() == 0
        assert attempts[0] == attempts[1] == payload
        box.db.close()
        with pytest.raises(ValueError):
            Outbox(path, "other-device")

    asyncio.run(scenario())


def test_actual_opcua_read_and_bad_quality():
    async def scenario():
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        server = Server()
        await server.init()
        server.set_endpoint(f"opc.tcp://127.0.0.1:{port}/")
        ns = await server.register_namespace("urn:millos:test")
        node = await server.nodes.objects.add_variable(ua.NodeId("cane", ns), "Cane", 250000.0)
        settings = config()
        settings["endpoint"] = f"opc.tcp://127.0.0.1:{port}/"
        async with server, Client(settings["endpoint"]) as client:
            first = (await collect(client, settings))["readings"][0]
            assert first["value"] == 250
            assert first["quality"] == "good" and first["source_at"]
            await node.write_value(
                ua.DataValue(
                    Value=ua.Variant(999.0),
                    StatusCode_=ua.StatusCode(ua.StatusCodes.BadSensorFailure),
                )
            )
            bad = (await collect(client, settings))["readings"][0]
            assert bad["value"] is None and bad["quality"] == "bad"

    asyncio.run(scenario())
