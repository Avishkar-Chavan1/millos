# Run the Daily Mill View locally

From the repo root on Windows, start the API in one PowerShell terminal. These commands use a separate SQLite demo file and the existing local API configuration. If setting up a fresh checkout, first install the dependencies and configure JWT_SECRET following the README.

```powershell
cd apps/api
$env:DATABASE_URL = 'sqlite:///./millos-daily-demo.db'
$env:MIGRATION_DATABASE_URL = $env:DATABASE_URL
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn millos_api.main:app --host 127.0.0.1 --port 8000
```

In another terminal from the repo root:

```powershell
cd apps/web
$env:MILLOS_API_URL = 'http://127.0.0.1:8000'
npm.cmd run dev -- --hostname localhost
```

In a third terminal from the repo root:

```powershell
cd apps/api
.\.venv\Scripts\python.exe scripts/demo_daily.py
```

Sign in at http://localhost:3000/login using the credentials printed locally. Open the printed report URL. Each run creates a separate synthetic mill. The example shows 1,000 t crushed, 105 t finished sugar, 10.5% reported recovery, and 40 minutes of recorded downtime. Open the feed interruption to see its equipment and pending inspection. The drive inspection has no linked action. Select centrifugation to see a missing reading, enter a whole cycle count, save, and reload. The selected shift is applied automatically.

## Reading a shift

The reporting date is the local date on which the saved handover starts. A shift includes its start and excludes its end, including overnight. To start an empty report, create a Shift Handover with both dates, then select its start date in Daily Mill View.

A stage uses the latest saved, non-voided production record with the exact metric key, canonical unit, shift label and timestamp in the window. A repeated value represents another reported total or spot reading. A warning identifies duplicates. Existing Production supports corrections, approval and voiding. Handover reports with the same name and overlapping windows can share matching production entries. Assign distinct names when they represent different shifts.

| Stage | Production metric | Unit |
|---|---|---|
| Intake | cane_received_t | t |
| Extraction | cane_crushed_t | t |
| Clarification | clear_juice_ph | pH |
| Evaporation | syrup_brix | °Bx |
| Crystallization | pan_strikes | count |
| Centrifugation | centrifuge_cycles | count |
| Drying and packing | finished_sugar_t | t |

Recovery = 100 × finished sugar / cane crushed for the selected window. Missing inputs or zero cane make it unavailable. Downtime counts the union of completed equipment breakdown intervals clipped to the shift, rounded to whole minutes. Open breakdowns appear with their status. A missing start cannot place a breakdown in a shift. With no completed intervals the view shows “Not reported”. This measure describes recorded equipment interruptions. A mill must verify which interruptions represent lost crushing time.

## API and checks

Under /api/v1/daily, GET /shifts accepts an optional day in YYYY-MM-DD format, GET /view requires shift_id, and POST /readings accepts shift_id, metric_key, value and event_at. An offsetless entry time is interpreted in the mill timezone. The existing production entry roles can save readings. The existing mill membership check scopes all requests. One shift handover can explicitly link its pending action to one breakdown.

The Daily form automatically attributes shift totals to the start of the selected shift. This is a reporting reference, not the time of measurement. Spot readings require a time selected within the shift. The displayed date follows the mill timezone, including overnight shifts. Spot selection is available for shifts of up to 48 hours; longer shifts can use Production entry with a full timestamp.

The Overview shift chart shows saved cane and sugar entries on the same tonne scale, with recorded downtime and recovery alongside. It refreshes every minute and displays the last check and last saved reading. Values are manual reports, and the calculated recovery is not a mill-approved efficiency measure.

The daily API regression in tests/test_auth_and_tenant_isolation.py covers overnight attribution, missing and zero values, overlapping downtime, link attribution and mill isolation. The mobile browser flow in e2e/synthetic-workflow.spec.ts covers registration through saved stage entry, reload and breakdown navigation.

## Verification on 12 December 2026

The full API suite passed 14 tests, including the restricted PostgreSQL role checks. SQLite and local PostgreSQL migrated to d4e8b0c71a92. Python lint, frontend lint, TypeScript and the production build passed. The two Chrome mobile workflow tests passed. The suite reports one upstream Starlette/httpx deprecation warning.

## Decisions and remaining risks

- Reuse existing production records with canonical keys and units. The latest received reading is the reported total or spot reading, with duplicate warnings. Mill personnel must validate each metric definition and reporting convention before operational adoption.
- Use saved handovers as shift windows. Repeated shift names with overlapping windows are ambiguous and should be distinguished by the mill.
- Link one pending handover action to one breakdown per handover in this version. Additional actions require a future structured action model.
- Completed breakdown intervals determine recorded interruption minutes. A mill must identify whether parallel equipment events actually stopped the process. Missing start times prevent attribution and open intervals remain incomplete.
- Local browser tests use a separate SQLite database. PostgreSQL is covered through API/RLS tests. Browser-to-PostgreSQL deployment validation remains.
- Historical SQLite timestamps created before UTC normalization may need review against the original local reports. This change adds UTC offsets to API responses and normalizes new entries. No historical records were rewritten.
