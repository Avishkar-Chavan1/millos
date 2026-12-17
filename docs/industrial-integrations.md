# MillOS industrial integrations

MillOS is a read-only consumer. The factory approves the endpoint, certificate, tag list,
polling interval and outbound HTTPS destination before installing the edge collector.
The MillOS API never opens a connection to a control network. The gateway reads OPC UA
Value attributes; it has no PLC write, method call or setpoint interface.

## Local demonstration

1. Start the API and frontend using the repository setup instructions. Apply API migrations
   with `cd apps/api; .venv/Scripts/python.exe -m alembic upgrade head`.
2. Create or sign into a workspace. In Integrations, register a **test** gateway scoped
   to the synthetic metrics and save the one-time credential securely.
3. In separate terminals, run `cd apps/gateway; .venv/Scripts/python.exe -m
   millos_gateway.simulator` and set `MILLOS_GATEWAY_TOKEN` in the edge process environment.
4. Copy `apps/gateway/config.example.json`, fill in the workspace ID, then run
   `.venv/Scripts/python.exe -m millos_gateway.worker --config <path>`.
5. Watch `process/view?mode=test` through the gateway preview. Test data is isolated
   from recorded mill telemetry. A recorded gateway requires an approved factory
   endpoint, encrypted OPC UA with a pinned server certificate and HTTPS ingestion.

The gateway uses a SQLite outbox so unsent batches survive a process restart. Repeated
deliveries are checked against the tenant, mode, metric and event timestamp. Stop
collection before the queue reaches its configured capacity. Never repurpose a test
gateway as recorded data.

## Edge installation

On Windows, install Python 3.12 or 3.13 on the approved integration host, then run
`cd apps/gateway; py -m venv .venv; .venv\Scripts\python.exe -m pip install .`.
Put the JSON config and certificate files in a folder readable only by the edge service
account. Set `MILLOS_GATEWAY_TOKEN` as a service environment variable. Start with
`.venv\Scripts\millos-gateway.exe --config C:\ProgramData\MillOS\edge.json` under a
dedicated low-privilege service account. Back up the SQLite outbox and configure the
Windows service manager to restart on failure.

For Docker, build with `docker build -t millos-edge apps/gateway` and mount the
approved config read-only at `/etc/millos-edge/config.json`, certificates read-only,
and a persistent volume at `/var/lib/millos-edge`. Supply `MILLOS_GATEWAY_TOKEN` through
the container runtime's secret mechanism. Set `outbox` in JSON to
`/var/lib/millos-edge/outbox.db`. Restrict egress to the approved OPC UA endpoint and
the MillOS HTTPS API.

## Factory onboarding

1. Obtain written approval from plant OT and safety owners. Identify the DCS/SCADA
   historian or OPC UA server that exposes read-only values in an industrial DMZ.
2. Ask the OT owner for an endpoint allowlist, server certificate, client certificate,
   permitted Node IDs, expected units and ranges, sampling interval, and egress policy.
3. Install the edge agent on the approved integration computer. Protect its config,
   private key, token and SQLite outbox with host file permissions and backups.
4. Create a recorded gateway and scoped mappings in MillOS. Review source units and
   conversion factors with a process engineer; do not infer them from tag names.
5. Validate connection and tag quality in a pilot. Compare timestamps and values with
   the historian, check stale states and loss of connectivity, then activate ongoing
   collection after plant approval.

The present implementation has a basic OPC UA polling edge and CSV/XLSX import. MQTT,
Modbus TCP, REST ingestion, OPC DA bridges and vendor historians are not implemented.
The synthetic OPC UA server is local test infrastructure, not evidence of compatibility
with a real mill. Per-agent rate limits, certificate lifecycle automation, full tag
discovery and subscriptions remain to be implemented before a factory deployment.
