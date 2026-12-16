# MillOS

**Operational visibility for sugar mills.** MillOS brings production reporting, maintenance follow-through, and shift handovers into one workspace.

> **Early-stage project:** MillOS is an evaluation build, not a production service. No customer, mill, or industrial equipment is connected.

## What it includes

- A Plant Overview with production, extraction, steam, power and loss indicators.
- An interactive cane-to-sugar flow and seven department monitoring pages.
- Historical charts, tenant-specific targets, process alerts, mass/energy balances and CSV reports.
- A clearly labelled simulation workspace with 30 days of hourly synthetic data.
- A separate historical replay lab using attributed, openly licensed biomass batch data.
- CSV/XLSX import with mapping, validation, preview and duplicate protection.
- A read-only OPC UA gateway with durable retries and separate test/recorded telemetry.
- A separate operations dashboard for recorded mill activity.
- Manual production reporting and equipment registers.
- Breakdown tracking and shift handovers.
- Account and mill-workspace setup for local evaluation.

The initial workflows are designed for human-entered operational records. MillOS does not send control commands to machinery.

See [Process monitoring](docs/process-monitoring.md) for metric definitions, data-mode boundaries,
calculation assumptions and the required database migration. After signing in, choose **Simulation**
to explore the demonstration plant; **Plant Overview** shows only recorded process readings.

Choose **Historical replay** to step through real public batch observations and test delivery
failures. See [Historical replay](docs/historical-replay.md) for provenance, units and limitations.

Choose **Data connections** to import process readings or provision an OPC UA gateway.
See [Data connections](docs/data-connections.md) and [Gateway setup](apps/gateway/README.md).

## Project structure

| Path | Purpose |
| --- | --- |
| `apps/web` | Next.js and TypeScript web application |
| `apps/api` | FastAPI API, SQLAlchemy models, and Alembic migrations |
| `apps/gateway` | Read-only OPC UA collector, durable outbox and local test simulator |
| `docs` | Product research, requirements, and engineering decisions |

## Run locally

### Requirements

- Python 3.12 or 3.13 and [uv](https://docs.astral.sh/uv/)
- Node.js and npm
- Docker Desktop with Docker Compose

### 1. Start PostgreSQL

From the repository root:

```powershell
docker compose up -d postgres
```

### 2. Configure and start the API

Create the API's local environment file if you do not already have one. It is ignored by Git.

```powershell
if (-not (Test-Path apps/api/.env)) { Copy-Item apps/api/.env.example apps/api/.env }
```

Open `apps/api/.env` and set `JWT_SECRET` to a unique random value for local development. The example separates the restricted runtime `DATABASE_URL` from the owner `MIGRATION_DATABASE_URL`, which Alembic uses for schema changes. These credentials are for local development only. In deployed environments, provide the migration URL only to a separate migration job, never to the API service.

In a new PowerShell terminal:

```powershell
Set-Location apps/api
uv sync --dev
uv run alembic upgrade head
uv run uvicorn millos_api.main:app --reload --host 127.0.0.1 --port 8000
```

### 3. Start the web app

In another terminal, from the repository root:

```powershell
Set-Location apps/web
npm ci
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). Choose **Create an evaluation account** to enter the workspace. Use synthetic or non-sensitive information; email recovery is not configured.

## Checks

```powershell
# From apps/api
uv run pytest -q
uv run ruff check src tests migrations scripts

# From apps/web
npm run lint
```

For the synthetic mobile browser workflow, start both local services, then run `npm run test:e2e` from `apps/web`. It uses Chrome at 390×844 and creates clearly synthetic accounts and records in the local evaluation database. It is not a PostgreSQL production test.

## Safety and data boundaries

Use synthetic or non-sensitive data in local evaluation. Do not connect real mill systems or rely on calculations as official factory accounts without the mill's review and approval. Initial machine connectivity is read-only; MillOS does not control PLCs or safety-critical machinery.

See [BUILD_PLAN.md](BUILD_PLAN.md) for project status, [ARCHITECTURE.md](ARCHITECTURE.md) for the system design, and [TESTING.md](TESTING.md) for verification details.
