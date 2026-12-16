# MillOS read-only OPC UA gateway

The collector reads configured OPC UA Value attributes only. It provides no machine
writes, method calls or network scanning. The separate simulator updates its own
loopback test nodes. Real connectivity requires the mill's authorization, OT network
review, allowlisted tags and an approved test window.

## Local test

Start the API with migrations applied. Open **Data connections**, create a **Test only**
gateway, select cane_rate, steam_pressure and power_generated, and download its config.
Save the credential shown once. From `apps/gateway`:

```powershell
uv sync --dev
uv run millos-opcua-simulator
```

In another terminal in the same folder:

```powershell
$env:MILLOS_GATEWAY_TOKEN = 'PASTE_THE_ONE_TIME_CREDENTIAL'
uv run millos-gateway --config gateway-config.json
```

The **Gateway test monitor** updates every five seconds. Test readings never enter
recorded Plant Overview. The simulator exposes `ns=2;s=cane_rate`,
`ns=2;s=steam_pressure`, and `ns=2;s=power_generated` at
`opc.tcp://127.0.0.1:4840/millos-test/`. Use `--once` for one collection/delivery cycle.

## Real mill commissioning

This connector supports **OPC UA only**, not OPC DA, Modbus or proprietary PLC drivers.
Obtain an approved endpoint, read-only account, node IDs, units and sampling interval
from the automation engineer. Create a separate **Recorded** gateway credential.
Replace every example node ID; `unit` is the MillOS canonical unit, with optional
`scale` and `offset` (kg/h to t/h uses scale 0.001).

Recorded mode requires this `security` object in the JSON config:

```json
{
  "certificate": "client.der",
  "private_key": "client-key.pem",
  "server_certificate": "approved-server.der"
}
```

The client uses Basic256Sha256 **SignAndEncrypt** and the supplied server certificate.
Obtain the server certificate through the mill's trusted process and trust the client
certificate on the server. Protect private keys with OS permissions. Set
`OPCUA_USERNAME` and `OPCUA_PASSWORD` in the service environment if required.
Unencrypted OPC UA is allowed only for test mode on loopback. Remote APIs require
HTTPS with certificate verification. Never expose PLC ports to the internet; the
gateway initiates outbound delivery through mill-approved network routes.

Install under a restricted service account and a site-managed service supervisor
(Windows service or systemd), with persistent storage, restart policy, monitored
logs and disk space. Service installation is site-specific. Validate units, clock
synchronization, bad quality, disconnect/reconnect and offline recovery with the
engineer before commissioning. Rotate credentials by creating a replacement with
a new outbox path, then revoking the old credential in MillOS.

## Delivery semantics

- `event_at` is UTC observation time, shared by a polling cycle. `source_at` retains
  the OPC UA SourceTimestamp, which can be older for unchanged values.
- Bad, uncertain or nonnumeric tags have null values, never a substituted zero.
- The SQLite outbox commits before delivery; original payloads survive restart and
  retries. The API atomically deduplicates by mill/mode/metric/timestamp. Conflicting
  readings return 409 without partial writes.
- The outbox is bound to API, mill, gateway and mode. Its 10,000-batch cap pauses
  collection without discarding queued data; this creates a visible sampling gap.
- Network/5xx failures retain data and back off up to 60 seconds. 401/403/409/422 stop
  the worker with queued data retained. Fix the cause before restarting.
- Gateway readings become stale after 60 seconds; use a polling interval below that
  for a live pilot. Last delivery is distinct from per-tag quality and observation age.
- `uv run pytest -q` checks secure defaults, retry/restart durability and actual OPC UA
  reads against a temporary local server, including bad quality.

See [data connections](../../docs/data-connections.md) and the
[asyncua client reference](https://opcua-asyncio.readthedocs.io/en/latest/api/asyncua.client.html).
