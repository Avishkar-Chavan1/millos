# Verification plan and current report

**Last verified:** 7 December 2026
**Scope:** local development environment only. The feature matrix records the evidence and gaps per workflow.

## Current milestone run — 10 December 2026

- Equipment archive/production void: Alembic upgraded the local SQLite and PostgreSQL development databases to `a64b8f0e12aa`. Ruff passed; **13 API tests passed** with restricted-role PostgreSQL URLs, including cross-mill archive/void denial, required reason, open-breakdown guard, preserved production revision, role denial, and overview exclusion.
- Web lint, TypeScript and production build passed. Chrome/Playwright at 390×844 passed **2 scenarios** against the local SQLite API: the existing two-mill operations flow and the new manager archive/void flow. The first UI rerun timed out while saving production; a later rerun with a longer wait passed both. Browser-to-PostgreSQL coverage remains outstanding.

- Follow-up local API run returned **10 passed, 2 PostgreSQL-only skipped** while Docker was unavailable. After Docker started, the restricted-role PostgreSQL run returned **12 passed** (including suspended-mill and unknown-role tests); Ruff passed.
- Chrome/Playwright at 390×844 passed one synthetic browser scenario: create mill A, equipment, production entry, breakdown and handover, then create mill B and confirm its production/equipment lists are empty. It used the local SQLite API, not PostgreSQL. Login/register forms now specify HTML POST to prevent a pre-hydration GET from putting form values in a URL.
- Request logging and staging configuration were added. `scripts/verify_restore.ps1` successfully restored the local PostgreSQL development database into a separate disposable database at migration `7c270b9dd97d`; selected table row counts matched, forced RLS on equipment remained enabled, and cleanup of the disposable database was verified. This does not prove managed backup automation or production recovery.
- Web lint, TypeScript check and production build passed after the Playwright dependency and auth-form POST change. `npm run test:e2e` requires the local API and web services running at ports 8000 and 3000 and creates synthetic records in the configured local database.

- Baseline API Ruff passed; pytest returned **7 passed, 2 PostgreSQL-only skipped**. The Docker Linux engine was unavailable, so local PostgreSQL/RLS checks could not run in this session.
- After the shift-creation permission change, Ruff passed and pytest returned **8 passed, 2 PostgreSQL-only skipped**. The new negative permission test passed.
- Frontend lint, `npx tsc --noEmit`, and `npm run build` passed.
- Historical CI/PostgreSQL results below were recorded on 7 December and are not represented as fresh checks.

API commands below run from `apps/api`; web commands run from `apps/web`.

## Current run record

- API lint: `.venv\Scripts\ruff.exe check src tests migrations` — passed.
- API tests with `MILLOS_PG_TEST_URL` and `MILLOS_PG_ADMIN_TEST_URL`: `.venv\Scripts\pytest.exe -o addopts= -q` — **9 passed**, with one upstream Starlette/httpx deprecation warning. The local run used the database URLs from `apps/api/.env.example`; credentials there are development-only placeholders.
- Frontend lint: `npm run lint` — passed.
- Frontend type-check: `npx tsc --noEmit` — passed.
- Production build and its TypeScript compilation: `npm run build` — passed.
- PostgreSQL: PostgreSQL 17 Compose service was healthy; local schema reached `ad81c4f13b2e`. A disposable fresh database also migrated to head using the migration-owner URL while the runtime URL was invalid; restricted application-role access was confirmed.
- Migration guard: `APP_ENV=production` without `MIGRATION_DATABASE_URL` was rejected before Alembic connected to a database.
- Browser smoke: 7 routes were loaded at 3 viewport widths (21 route/viewport checks). All returned HTTP 200, no horizontal document overflow was observed, and no page exceptions were reported.
- Browser authentication check against the isolated PostgreSQL-backed API: signup rejected a reserved `.invalid` email with a visible validation message and no React runtime error. A synthetic valid signup and membership lookup succeeded; the local PostgreSQL connection then timed out on subsequent workspace requests, returning 500, so production entry→approval→correction could not be completed through the browser.
- Cleanup of that synthetic browser signup is pending because the local PostgreSQL connection was unavailable; remove only the synthetic test tenant/user when database connectivity returns.
- GitHub Actions run 3 for `efcd71e` — **success**. The API job passed Ruff, restricted-role database provisioning, Alembic upgrade, and **9 tests**; the web job passed lint and production build. One upstream Starlette/httpx deprecation warning and the runner's Node.js 20 deprecation warning remain.

## Test evidence limits and known gaps

- The previous local browser smoke test used the SQLite-backed development API. It was not a browser-to-PostgreSQL operational workflow test. Production review/correction UI has only been build-verified in this run.
- The attempted browser-to-PostgreSQL workflow was blocked by local database connection timeouts after signup; API behavior remains covered by the passing restricted-role test suite.
- PostgreSQL integration tests exercise selected tenant-scoped API paths using a restricted role and two synthetic tenants. They do not prove every route or permission boundary secure.
- Browser checks verified route rendering and viewport overflow only. They are not automated end-to-end data-entry tests, device tests, keyboard audits, or accessibility scans.
- No import/export, maintenance, password recovery, email verification, backup/restore, performance, or real-device tests exist.
- The application has not been tested with customer data or connected to industrial equipment.
- Starlette's `TestClient` currently triggers an upstream deprecation warning concerning `httpx`; dependency compatibility should be reviewed separately.

## Planned test layers

- API: validation, auth lifecycle, complete server-side RBAC, tenant isolation, operational state transitions, audit history, and error behavior.
- PostgreSQL: migration upgrade/rollback policy, integrity constraints, forced RLS under the restricted role, cross-tenant read/write denial, and backup/restore.
- Web: automated operational workflows through the browser and API, loading/error/empty states, responsive layout, keyboard access, and automated accessibility checks.
- Ingestion: CSV/Excel/API validation, idempotency, retries, conflict visibility, failed-event handling, provenance, and safe export.
- Gateway (simulator only): outage/store-forward, restart/backlog, duplicate delivery, clock skew, and disconnect/recovery. No real OT testing without authorization.
- Security: tenant isolation, role escalation, injection, XSS/CSRF, rate limits, secret handling, dependency review, and secure upload/export behavior.

Passing checks are not customer acceptance, security certification, or proof of pilot/production readiness.
