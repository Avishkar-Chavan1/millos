"""No OPC UA writes or method calls. Reads only configured Value attributes."""

import argparse
import asyncio
import json
import logging
import math
import os
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlparse

import httpx
from asyncua import Client
from asyncua.crypto.security_policies import SecurityPolicyBasic256Sha256

log = logging.getLogger("millos.gateway")


def validate_config(config):
    mode = config.get("mode", "test")
    if mode not in ("test", "recorded"):
        raise ValueError("mode must be test or recorded")
    api = urlparse(config["api_url"])
    local = api.hostname in ("localhost", "127.0.0.1", "::1")
    if api.scheme != "https" and not (api.scheme == "http" and local):
        raise ValueError("HTTPS is required except for a local API")
    if api.username or api.password or api.query or api.fragment:
        raise ValueError("API URL must not contain credentials or query parameters")
    opc = urlparse(config["endpoint"])
    if opc.scheme != "opc.tcp" or opc.username or opc.password:
        raise ValueError("Use an opc.tcp endpoint without embedded credentials")
    if not (mode == "test" and opc.hostname in ("localhost", "127.0.0.1", "::1")):
        approved = config.get("approved_endpoints", [])
        if not approved or config["endpoint"] not in approved:
            raise ValueError("OPC UA endpoint must be explicitly approved in approved_endpoints")
    if not config.get("security"):
        if mode != "test" or opc.hostname not in ("localhost", "127.0.0.1", "::1"):
            raise ValueError("Unencrypted OPC UA is allowed only for the local test simulator")
    elif not all(
        config["security"].get(k) for k in ("certificate", "private_key", "server_certificate")
    ):
        raise ValueError("Client certificate, private key and pinned server certificate required")
    if not 1 <= config.get("interval_seconds", 5) <= 3600:
        raise ValueError("Interval must be 1–3600 seconds")
    tags = config.get("tags", [])
    if not 1 <= len(tags) <= 27 or len({t["metric_key"] for t in tags}) != len(tags):
        raise ValueError("Configure 1–27 distinct metrics")
    for tag in tags:
        if not tag.get("node_id") or not tag.get("unit") or not tag.get("metric_key"):
            raise ValueError("Every tag needs a node_id, metric_key and canonical unit")
        for field, default in (("scale", 1), ("offset", 0)):
            if not math.isfinite(float(tag.get(field, default))):
                raise ValueError("Scale and offset must be finite")
    return config


class Outbox:
    def __init__(self, path, identity, capacity=10000):
        self.db = sqlite3.connect(path)
        self.capacity = capacity
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("CREATE TABLE IF NOT EXISTS identity (value TEXT NOT NULL)")
        previous = self.db.execute("SELECT value FROM identity").fetchone()
        if previous and previous[0] != identity:
            self.db.close()
            raise ValueError("This outbox belongs to a different gateway; use a new outbox path")
        if not previous:
            self.db.execute("INSERT INTO identity VALUES (?)", (identity,))
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS queue (id INTEGER PRIMARY KEY, body TEXT NOT NULL)"
        )
        self.db.commit()

    def count(self):
        return self.db.execute("SELECT count(*) FROM queue").fetchone()[0]

    def add(self, body):
        if self.count() >= self.capacity:
            raise RuntimeError("Outbox full: collection paused; no queued data discarded")
        self.db.execute("INSERT INTO queue(body) VALUES (?)", (json.dumps(body, allow_nan=False),))
        self.db.commit()

    def first(self):
        return self.db.execute("SELECT id, body FROM queue ORDER BY id LIMIT 1").fetchone()

    def acknowledge(self, identifier):
        self.db.execute("DELETE FROM queue WHERE id=?", (identifier,))
        self.db.commit()


async def collect(client, config):
    observed = datetime.now(UTC).isoformat()
    readings = []
    for tag in config["tags"]:
        value, source_at, quality = None, None, "bad"
        try:
            data = await client.get_node(tag["node_id"]).read_data_value(raise_on_bad_status=False)
            quality = (
                "good"
                if data.StatusCode.is_good()
                else "uncertain"
                if data.StatusCode.is_uncertain()
                else "bad"
            )
            if data.SourceTimestamp:
                source_at = data.SourceTimestamp.astimezone(UTC).isoformat()
            if quality == "good":
                raw = data.Value.Value
                if isinstance(raw, bool) or not isinstance(raw, (float, int)):
                    raise ValueError("Tag is not numeric")
                value = float(raw) * float(tag.get("scale", 1)) + float(tag.get("offset", 0))
                if not math.isfinite(value) or value < 0 or value > 1_000_000_000:
                    raise ValueError("Invalid value")
                if (tag["unit"] in ("%", "°Bx") and value > 100) or (
                    tag["unit"] == "pH" and value > 14
                ):
                    raise ValueError("Invalid physical range")
                value = round(value, 6)
        except Exception:
            # Do not log endpoints, credentials, or raw plant values.
            quality, value = "bad", None
            log.warning("Could not read configured metric %s", tag["metric_key"])
        readings.append(
            dict(
                metric_key=tag["metric_key"],
                unit=tag["unit"],
                value=value,
                quality=quality,
                event_at=observed,
                source_at=source_at,
            )
        )
    return {"mode": config.get("mode", "test"), "readings": readings}


async def deliver(http, outbox, url, headers):
    item = outbox.first()
    if not item:
        return True
    response = await http.post(url + "/api/v1/connections/ingest", content=item[1], headers=headers)
    if response.status_code in (401, 403, 409, 422):
        raise RuntimeError(
            f"Delivery blocked ({response.status_code}); queue retained. "
            "Fix credentials/configuration before restarting."
        )
    response.raise_for_status()
    outbox.acknowledge(item[0])
    return True


async def run(config, once=False):
    validate_config(config)
    token = os.environ.get("MILLOS_GATEWAY_TOKEN")
    if not token:
        raise ValueError("Set MILLOS_GATEWAY_TOKEN in the service environment")
    url = config["api_url"].rstrip("/")
    identity = f"{url}|{config['tenant_id']}|{token.split('.')[0]}|{config.get('mode', 'test')}"
    outbox = Outbox(config.get("outbox", "gateway-outbox.db"), identity)
    headers = {
        "Authorization": f"Bearer {token}",
        "X-Mill-ID": config["tenant_id"],
        "Content-Type": "application/json",
    }
    client = None
    delay = 1
    connect_delay = 1
    async with httpx.AsyncClient(timeout=15, follow_redirects=False) as http:
        try:
            while True:
                batch = None
                if outbox.count() < outbox.capacity:
                    try:
                        if client is None:
                            client = Client(config["endpoint"], timeout=5)
                            if security := config.get("security"):
                                await client.set_security(
                                    SecurityPolicyBasic256Sha256,
                                    security["certificate"],
                                    security["private_key"],
                                    server_certificate=security["server_certificate"],
                                )
                            if username := os.environ.get("OPCUA_USERNAME"):
                                client.set_user(username)
                                client.set_password(os.environ.get("OPCUA_PASSWORD", ""))
                            await client.connect()
                        batch = await collect(client, config)
                        await client.check_connection()
                        connect_delay = 1
                    except Exception:
                        log.warning("OPC UA unavailable; reconnecting on next cycle")
                        connect_delay = min(connect_delay * 2, 60)
                        if client:
                            try:
                                await client.disconnect()
                            except Exception:
                                pass
                        client = None
                else:
                    log.error("Outbox full; collection paused until deliveries succeed")
                # Disk errors are fatal, not misreported as an OPC UA outage.
                if batch is not None:
                    outbox.add(batch)
                try:
                    for _ in range(20):
                        if not outbox.first():
                            break
                        await deliver(http, outbox, url, headers)
                    delay = 1
                except (httpx.HTTPError, OSError):
                    log.warning("Delivery unavailable; %s batches retained", outbox.count())
                    delay = min(delay * 2, 60)
                if once:
                    if batch is None:
                        raise RuntimeError(
                            "No OPC UA batch collected; check the endpoint and queue"
                        )
                    return outbox.count()
                await asyncio.sleep(max(config.get("interval_seconds", 5), delay, connect_delay))
        finally:
            try:
                if client:
                    await client.disconnect()
            finally:
                outbox.db.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    pending = asyncio.run(run(config, args.once))
    if args.once and pending:
        raise SystemExit("Delivery pending; data retained in outbox")


if __name__ == "__main__":
    main()
