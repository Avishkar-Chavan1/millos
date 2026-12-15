# Process monitoring

The main `/workspace` route is Plant Overview. The previous dashboard is preserved at
`/workspace/operations`; production, equipment, breakdowns, Daily Mill View and handovers
remain at their existing URLs.

## Data modes

- **Recorded** reads non-voided manual process records for the selected tenant, within
  the selected 1, 7 or 30 day window. No simulation fallback occurs. Values must use the
  exact metric keys and units listed in Configuration. Future readings, wrong units and
  negative values are excluded. Balances use only inputs with the same event timestamp;
  earlier values are not silently carried forward. Samples older than two hours are stale.
- **Simulation** generates 720 hourly samples across the latest 30 days, deterministically
  from UTC timestamps. It never inserts production records. Daily steam and evaporation
  excursions demonstrate alerts. All pages and exports identify simulation explicitly.

Department pages cover milling, clarification, evaporation, crystallization, boilers,
power and water. The process diagram links to these pages; material stream buttons show
the latest sample. Charts offer 24 hours, 7 days and 30 days, target bands and an accessible
data table. Reports export timestamped readings with mode and units as CSV.

## Targets and security

Apply the migration before starting the updated API:

```powershell
cd apps/api
uv run alembic upgrade head
```

`process_targets` is unique by tenant, data mode and metric. Owners and factory managers
may change targets; all authorized mill members may read them. Changes produce audit logs.
Every process endpoint uses the existing membership authorization. The new table enables
and forces PostgreSQL row-level security with the same tenant policy as operations tables.
Simulation targets cannot change recorded targets. Existing deployment database grants
must include this new table (the documented default privileges cover future tables).

## Calculation basis

All material flows are tonnes/hour, power is MW, specific enthalpy and fuel lower heating
value are kJ/kg. Recovery = sugar/cane × 100; steam on cane = process steam/cane × 100.
Zero denominators and incomplete input sets return null, displayed as an em dash.

Mass residual = cane + imbibition − bagasse − sugar − filter cake − molasses − evaporated
water − unaccounted mass. It is a simplified process boundary: fresh water and recovered
condensate describe utilities and are not added again to this process balance.

Net power export = generated − internal power. Negative export means net import.
Boiler fuel input = bagasse burned × lower heating value / 3600.
Useful boiler heat = boiler steam × (steam enthalpy − feedwater enthalpy) / 3600.
Boiler loss = fuel input − useful boiler heat. Negative loss flags inconsistent inputs;
the application does not clamp it to zero. Process steam duty is a separate estimate
using a fixed 2200 kJ/kg enthalpy drop, clearly disclosed in the interface.

These are monitoring estimates, not official factory accounts or machine controls.
Pol extraction and boiler efficiency are supplied measurements, not inferred from
incomplete laboratory or combustion data. Simulation mass streams close by construction.

## Verification

`tests/test_process.py` covers balance arithmetic, 720-sample mass closure, zero and missing
inputs, authentication, cross-tenant denial, target mode separation, role enforcement,
validation, incorrect units and stale readings. The existing API suite remains applicable.
`e2e/process-workflow.spec.ts` exercises empty recorded data, simulation history, stream
inspection, target persistence, all departments, CSV export and mode separation. It also
captures desktop/mobile screenshots and checks horizontal overflow.

Run `uv run pytest`, `uv run ruff check src tests migrations scripts`, `npm run lint`,
`npx tsc --noEmit`, `npm run build`, and `npm run test:e2e` with local services running.
PostgreSQL RLS integration tests require `MILLOS_PG_TEST_URL`; SQLite cannot prove RLS.

### Verification performed, 14 December 2026

- Production build, TypeScript and web lint passed.
- Python lint passed; the full API suite passed 15 tests and skipped the two
  PostgreSQL-only tests because no test connection was configured.
- All three browser workflows passed against the production build, including
  both existing operations tests and the new process workflow. Desktop (1440 px)
  and mobile (390 px) screenshots were visually inspected.
- All migrations applied successfully to a separate SQLite browser-test database.
- The browser test services use `apps/api/process-browser-test.db`, an ignored,
  synthetic-only database. Existing local operational databases were not migrated
  or changed by this verification. Apply the migration when using those databases.
