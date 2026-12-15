# Historical biomass replay

Open **Historical replay** in the workspace navigation. Create a replay, then choose
Next batch or Play. One original dated batch is delivered per step, with a configurable
one- or five-second playback delay. This is accelerated batch replay, not a reconstruction
of the original measurement cadence and not live sugar-mill telemetry.

## Public source and licence

The bundled source is `Other/BiomassTracker.csv` from ORNL-RSEI/SMDemoBioref at revision
`44a87599ece6208ac40ccf9809b3c3ee12add4fa`, linked by the
[ORNL BioEnergy KDF](https://bioenergykdf.ornl.gov/stan-mayfield-demonstration-biorefinery).

- [Pinned CSV](https://github.com/ORNL-RSEI/SMDemoBioref/blob/44a87599ece6208ac40ccf9809b3c3ee12add4fa/Other/BiomassTracker.csv)
- [Source licence](https://github.com/ORNL-RSEI/SMDemoBioref/blob/44a87599ece6208ac40ccf9809b3c3ee12add4fa/LICENSE): CC BY 4.0.
- Attribution: Welch, J.N., I. Nieves, E. Castro, V.R. Berrio, W. Vermerris,
  K.T. Shanmugam, L. Ingram and W.J. Sagues (2022). *SMDemoBioref: Data from the
  University of Florida Stan Mayfield Demonstration Biorefinery*. Zenodo.
  https://doi.org/10.5281/zenodo.5682711

The original CSV and licence are bundled under
`apps/api/src/millos_api/data/biomass`. Data are supplied without warranty, with no implied
endorsement by the authors or institutions. Attribution, conversion rules and original
cells are shown in the app and included in replay JSON exports.

The canonical CSV SHA-256 (UTF-8, CRLF normalized to LF) is
`b7d525889024d24a71b1c9ed8619c09d879423ae417aef42875224145ef8f6be`.
The automated source test protects against accidental changes. New source versions must
be deliberately reviewed; an existing replay refuses to advance if its source hash changes.

## Import findings

There are **30 source rows**, with 21 numeric density values, 21 numeric dry-matter
fractions and 15 numeric dry-feed rates. Dates decode to 2009-02-17 through 2015-11-02.

| Source | Interpretation |
| --- | --- |
| Date | Excel 1900 serial dates, origin 1899-12-30; explicit importer assumption |
| Density, g/L | Same numeric value in kg/m³ |
| Dry-matter fraction | Multiply by 100 for percent |
| Dry feed, lb/h | Multiply by 0.45359237 for kg/h |
| NA / blank | Unavailable, never zero |
| `35-40%` | Retain original range; no single numeric estimate |
| Truckload tons / text | Retain raw; weight basis is unspecified, so no conversion |

Rows are sorted by source date and original CSV row. Batch ID `10031` occurs twice on
different dates; both observations remain. Source dates describe batch receipt/log dates
and may differ from actual measurement dates. There is no source time-of-day or timezone,
so the app does not invent a UTC sensor timestamp. Replay receipt time is separate UTC data.

These are bagasse-to-ethanol biorefinery batch measurements. They are not mapped to cane
throughput, sugar production, boiler fuel consumption or other unrelated mill metrics.
No complete mass or energy balance is possible with this source, and no such balance is
shown. Published sugar-mill benchmarks were not added or used to recalibrate simulation.

## Replay and fault testing

- Each session belongs to the selected tenant and creating user. Reads and writes require
  an authorized membership; another member cannot change the creator's playback.
- Sessions persist in `replay_sessions`, separate from `production_records` and process
  targets. PostgreSQL RLS is enabled and forced on the new table.
- `POST /api/v1/replay/sessions/{id}/advance` accepts `expected_position`. Repeating an
  earlier request returns the saved state without a duplicate delivery. An atomic
  position comparison protects concurrent advancement.
- Reload resumes at the saved position, paused. Playback timers stop when the page is
  inactive. A transport error pauses playback; retry uses the same saved position.
- **Drop every fifth batch** records an explicit test drop, with unavailable displayed
  measurements and intact source provenance. It is not a source-data defect.
- **Simulate outage** stops local delivery requests until restored. This tests delivery
  suspension and restart; it does not emulate a physical industrial gateway or backlog.
- Configurable dry-matter limits produce replay-only test alerts. Defaults of 40–65%
  are demonstration settings, not approved plant thresholds. Missing and dropped values
  cannot create threshold alerts.
- JSON exports include source metadata, licence, original cells, receipt times and test
  delivery status. They can be compared to the original CSV.

## Run and verify

Apply migrations using the intended database configuration before starting the API:

```powershell
cd apps/api
uv run alembic upgrade head
uv run pytest -q
uv run ruff check src tests migrations scripts
```

From `apps/web`, run `npm run lint`, `npx tsc --noEmit`, `npm run build`, then run
`npm run test:e2e -- replay-workflow.spec.ts` against the local services.
The browser test covers source attribution, target alerts, intentional drops, saved
position, an aborted network request, recovery, automatic playback, JSON export,
desktop/mobile layout and isolation from Plant Overview.

Verification completed locally: 17 API tests passed, two PostgreSQL-only tests skipped,
all four browser workflows passed, Python/web lint and TypeScript passed, and the
production build passed. The replay migration applied to the separate synthetic SQLite
test database. Desktop and mobile replay screenshots were inspected. PostgreSQL RLS
integration remains dependent on the configured PostgreSQL CI/test environment.
