"""Loopback-only OPC UA test server. Never represents real plant data."""

import asyncio
import math

from asyncua import Server, ua


async def serve():
    server = Server()
    await server.init()
    server.set_endpoint("opc.tcp://127.0.0.1:4840/millos-test/")
    server.set_server_name("MillOS TEST simulator — synthetic readings")
    server.set_security_policy([ua.SecurityPolicyType.NoSecurity])
    ns = await server.register_namespace("urn:millos:test")
    plant = await server.nodes.objects.add_object(ns, "TestMill")
    definitions = [("cane_rate", 250), ("steam_pressure", 45), ("power_generated", 18)]
    nodes = [
        (await plant.add_variable(ua.NodeId(key, ns), key, float(value)), value)
        for key, value in definitions
    ]
    async with server:
        tick = 0
        while True:
            for node, nominal in nodes:
                await node.write_value(nominal * (1 + 0.02 * math.sin(tick / 10)))
            tick += 1
            await asyncio.sleep(1)


def main():
    asyncio.run(serve())
