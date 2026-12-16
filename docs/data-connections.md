# File imports and OPC UA telemetry

Open `/workspace/connections`. Owners and factory managers can preview/commit imports,
create scoped gateway credentials and revoke them. Other members can view connection
status, import history and the test monitor. All access is tenant-scoped, including
PostgreSQL FORCE RLS on the new tables.

## Installation

From `apps/api`, run `uv sync --dev` and `uv run alembic upgrade head`. Migration
`a913cc820e44` follows `f8b032c4d561`, adding `data_imports`, `gateways` and
`telemetry_samples`. PostgreSQL runtime-role grants must cover these tables; use
the existing default grants when provisioning. See [gateway setup](../apps/gateway/README.md).
Imports and telemetry do not create approved production totals or change operations records.

## Import contract

CSV must be UTF-8 and comma-separated with unique nonempty headers. XLSX uses the first
worksheet; `.xls` is unsupported. Limits: 2 MB file, 20 MB expanded workbook, 100 columns,
5,000 source rows and 10,000 measurements. Mapped formula cells are rejected, never
evaluated. The XML parser uses defusedxml.

Long layout (map the four columns in the UI):

```csv
timestamp,metric_key,value,unit
2026-12-15T09:00:00+05:30,cane_rate,250,t/h
2026-12-15T09:00:00+05:30,power_generated,18000,kW
```

For long-format files, `sugar_production`, `pol_extraction`, `process_steam` and
`unaccounted_mass` are accepted aliases for `sugar_rate`, `extraction`, `steam_rate`
and `loss_rate`. Imported readings are stored with the canonical catalog keys.

Wide layout (map Cane to cane_rate / kg/h and Power to power_generated / kW):

```csv
Time,Cane,Power
2026-12-15T09:00:00+05:30,250000,18000
```

Mappings apply to instantaneous measurements or rates, **not shift totals**. Do not
map tonnes crushed per shift to t/h. Supported conversions: kg/h → t/h, kW → MW,
kPa → bar. Other units must match the catalog exactly. Values must be finite,
nonnegative and at most 1 billion; percentage/Brix ≤100 and pH ≤14. Storage rounds
to six decimal places.

ISO dates and native Excel datetime cells are accepted. Explicit offsets are normalized
to UTC. Naive timestamps use the selected fixed UTC offset (India +330 minutes), not
a daylight-saving timezone resolver. Dates before 2000 or over five minutes in the
future are rejected. Missing mapped cells, duplicate metric/timestamps within the
file, unknown metrics and unit mismatches produce row errors. Empty rows are ignored.
No interpolation or default zero is applied.

The upload screen detects the standard column names for each new file. File imports
and live gateway setup are separate tabs. Preview shows valid rows even when other
rows need correction; commit stays disabled until all issues are fixed. Timestamp
errors identify the file row, original cell value and reason. A future-date summary
shows the API's clock at validation, with the five-minute clock-skew tolerance.
Remember that `Z` means UTC: 11:33Z is 17:03 in India. Changing the naive timestamp
offset does not change a timestamp already marked `Z` or another explicit offset.

The downloadable sample uses one shared timestamp, one minute before the API clock,
so sample rows are aligned and not affected by an incorrectly advanced browser clock.
It contains example values; replace these with your own observations before production use.

Preview stores normalized readings, filename, file SHA-256, actor and validation
errors, not the original workbook. Correct **all** errors before commit. A commit
is atomic and retry-safe. Exact duplicates already in telemetry are skipped;
conflicting value/quality at the same mill/mode/metric/UTC time aborts the entire
commit. Manual production records are outside this telemetry deduplication domain.
Old imports remain stored even outside the dashboard window. Preview and commit
are audited. File-supplied tenant identifiers are never trusted.

## Gateway contract

Creation returns a random credential once (`gateway-UUID.secret`); only its SHA-256
is stored. It authorizes one mill, a fixed test/recorded mode and selected metrics.
It is not a user login token. Rotation means create/provision a replacement and revoke
the old credential. Revocation and ingestion lock the gateway row. Disabled mills
reject ingestion. Gateway creation/revocation are audited.

POST `/api/v1/connections/ingest` with `Authorization: Bearer <gateway credential>`
and `X-Mill-ID: <mill UUID>`:

```json
{
  "mode": "test",
  "readings": [{
    "metric_key": "cane_rate", "value": 250, "unit": "t/h",
    "event_at": "2026-12-15T03:30:00Z",
    "source_at": "2026-12-15T03:29:59Z", "quality": "good"
  }]
}
```

Maximum 500 readings/request. Units must be canonical. Quality is good, uncertain
or bad; nongood readings have null values. Responses contain inserted/duplicate
counts. A unique database constraint and tenant serialization protect deduplication.
Observation time, OPC UA source time, receipt time, quality and source identity are retained.

## Display and pilot limits

Recorded dashboards poll every five seconds and include manual, imported and recorded
gateway measurements. This is monitoring, not deterministic real-time control. Cards
show each metric's latest timestamp and source. Bad quality replaces an older good
value with unavailable. Gateway readings are stale after 60 seconds; import/manual
readings after two hours. Stale readings do not generate current threshold alerts.
Source-time age alone is not treated as sensor failure because unchanged OPC UA tags
may retain their last-change timestamp. Balances require all inputs at **exactly the
same timestamp**, never a mixture of independent latest values.

History is bounded to the latest 10,000 readings per source category in a 1–30 day
window; the UI announces truncation. This is a pilot limit, not a historian capacity
claim. High-volume deployment needs aggregation, retention, load testing and monitoring.
Test gateway data appears only in the labelled connection test monitor. Generated
Simulation and public historical replay remain separate.

## Endpoints (under `/api/v1`)

- GET `/connections/catalog`, `/connections/imports`, `/connections/gateways`
- GET `/connections/template`: sample CSV generated using the server clock
- POST `/connections/inspect`: filename + base64 file; headers/sample rows
- POST `/connections/imports/preview`: file + timestamp and long/wide column mapping
- POST `/connections/imports/{id}/commit`: commit validated server-side preview
- POST `/connections/gateways`: name, mode, metric_keys; one-time secret
- POST `/connections/gateways/{id}/revoke`
- POST `/connections/ingest`: device-authenticated batch delivery

Browser calls use the existing authenticated Next.js proxy. Gateways call the API directly.

## Verification

The revised importer also has a frozen-clock regression reproducing a 100-reading
file that extends into the future: 32 valid readings and 68 labelled future-date
issues at the test clock. The four focused importer/API tests and redesigned browser
workflow pass, including automatic column detection, future-date feedback, CSV/XLSX
uploads and separate gateway navigation.

- API suite: 20 tests passed, including XLSX formulas/units/timezones, preview and atomic
  commit, duplicates/conflicts, tenant permissions, credential scope/revocation,
  test/recorded separation and bad/stale telemetry. Two existing PostgreSQL-only tests
  require a configured PostgreSQL test service and were skipped locally.
- Gateway: four tests cover security defaults, durable restart/retry, an actual
  loopback OPC UA server with bad quality, and the complete OPC UA → worker → HTTP API
  → process-view path. For the last test set `MILLOS_GATEWAY_TEST_API` to your migrated
  local test API. It creates a clearly synthetic workspace and revokes its credential.
- Browser: all five workflows passed, including CSV validation, XLSX wide mapping,
  recorded imports, dashboard polling/bad quality, credential revocation and existing
  operations, simulation and replay regressions. Desktop and mobile layouts checked.
- Web lint, TypeScript production build and Python lint passed. The new migration was
  applied to the synthetic local SQLite database. Real mill hardware, encrypted OPC UA
  commissioning, PostgreSQL deployment and industrial load are not verified by these tests.
