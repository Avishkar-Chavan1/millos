# Verification plan and current report

## Planned test layers

- Frontend: type-check, lint, accessible component behavior, responsive smoke, and end-to-end operational flows.
- API: domain rules, request/response validation, auth, role permissions, tenant isolation, pagination, audit and error behavior.
- PostgreSQL: migrations, constraints, row-level security with distinct app roles and tenants, backup/restore.
- Ingestion: CSV validation, idempotency, retry, invalid event quarantine, provenance, conflicts.
- Gateway: simulator-only outage/store-forward/restart/backlog/clock skew/device disconnect. No real OT test without authorization.
- Security: IDOR, escalation, injection, XSS/CSRF, secret scanning, dependency review, upload limits.

## Run record — 7 December 2026

- API: `uv run ruff check src tests migrations` — passed.
- API: `uv run pytest -q` with local PostgreSQL app/admin test URLs — 5 passed. This includes direct RLS isolation and authenticated API tenant isolation under the restricted app role.
- API: `uv run pytest -q` without PostgreSQL integration URLs — 3 passed, 2 PostgreSQL-only tests skipped as expected.
- Database: Alembic upgraded the local SQLite migration database and local PostgreSQL 17 development container to revision `ad81c4f13b2e`.
- Frontend: `npm run lint`, `npx tsc --noEmit`, `npm run build` — all passed. Production build generated the public/auth/workspace routes.
- Warning: Starlette emits a deprecation warning about using `httpx` with TestClient and recommends `httpx2`.

These checks are local development evidence only. Visual/browser QA, mobile-device QA, accessibility audit, backup restore, performance, and security review remain outstanding. Passing API tests do not validate domain formulas or workflows with mill personnel.
