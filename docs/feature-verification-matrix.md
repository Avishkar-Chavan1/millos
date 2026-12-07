# MillOS feature verification matrix

**Audit date:** 7 December 2026
**Checkpoint:** `0049e20` (`main` before this audit's changes)
**Scope:** Tracked application code, migrations, tests, Docker configuration, CI, and product/engineering documentation. Local runtime and databases were inspected; no production environment or customer data was accessed.

Statuses describe the evidence below, not commercial or production readiness:

- **Working and verified:** the stated behavior passed a reproducible test in the stated scope.
- **Implemented but unverified:** code exists, but no adequate runtime or automated test evidence was found.
- **Partially implemented:** some of the requested workflow exists, with material capability or authorization gaps.
- **Broken:** observed behavior fails its stated contract.
- **Missing:** no implementation was found.

| Feature | Status | Implementation and verification evidence | Remaining gap / release risk |
|---|---|---|---|
| Local app startup and health | Working and verified | Next.js home, login, registration, and workspace routes returned HTTP 200 in the local browser; API `/health/live` and `/health/ready` returned alive/ready. | This verifies local development only. Browser requests used the local SQLite API, not a deployed service. |
| PostgreSQL migrations and restricted role | Working and verified | PostgreSQL 17 Compose service was healthy at revision `ad81c4f13b2e`. A disposable fresh database migrated to head using `MIGRATION_DATABASE_URL` while the runtime URL was deliberately unreachable; `millos_app` could query the migrated table. Its role flags were non-superuser, non-owner, and non-`BYPASSRLS`; it had no schema `CREATE` privilege. | No staging or managed PostgreSQL deployment has been provisioned. Migration credentials must remain outside the API runtime in deployed environments. |
| Authentication | Partially implemented | Register, login, `/me`, Argon2 password hashing, and expiring JWTs exist. API tests cover registration/login and now verify failed token issuance does not leave a committed account. | Registration is disabled in production until email verification exists. Password recovery, email verification, invitations, rate limiting, MFA, and token revocation are absent. |
| Tenant selection and API isolation | Working and verified (tested paths only) | `get_context` resolves an active membership before setting PostgreSQL transaction-local tenant context. PostgreSQL RLS uses `ENABLE` and `FORCE`; app-role tests use two synthetic mill accounts and verify isolation for equipment, production lists, breakdowns, and handovers, including foreign update/acknowledgement attempts. | This does not certify every endpoint or protect the global `users` identity table with RLS. A broader authorization review and more negative tests remain required. |
| Server-side RBAC | Partially implemented | Role checks exist for department/equipment management and breakdown updates. | Production entry, breakdown reporting, shift creation, and acknowledgement accept any authenticated member. Department-scoped permissions and role-specific UI are incomplete. |
| Mill onboarding and configuration | Partially implemented | Evaluation registration creates a tenant and owner membership; users can create/list departments. | No mill profile/timezone configuration, production lines, employee invitations, role administration, or onboarding checklist. |
| Equipment register | Working and verified (API scope) | Tenant-scoped equipment create/list and department association exist; API and PostgreSQL tenant tests cover equipment reads/writes. | No equipment editing/history, production-line hierarchy, bulk import, or browser-to-PostgreSQL workflow test. |
| Production reporting | Partially implemented | Manual records preserve metric, decimal value, unit, shift label, event time, received time, source, status, optional department, and notes. SQLite and restricted-role PostgreSQL API tests cover creation/list isolation. | No entered-by/approved-by fields, review/approval workflow, correction history, date/shift filters, equipment/line attribution, or exports. |
| Breakdown workflow | Partially implemented | Report/list/update endpoints support assignee membership checks, status, end time, resolution notes, and audit action rows; resolution now rejects an end time that is not after the recorded start. Restricted-role PostgreSQL tests cover report, resolve, and cross-tenant access attempts; a focused API test covers time ordering. | No dedicated detail/history view, event-by-event correction history, structured cause, downtime calculation, SLA/overdue handling, or browser workflow test. |
| Shift handovers | Partially implemented | Create/list/acknowledge endpoints store report and acknowledgement timestamps; PostgreSQL tests cover create, acknowledgement, and cross-tenant attempts. | Acknowledgement is not bound to a receiving user/shift, responsibility assignment is absent, and no edit/history workflow exists. |
| Maintenance planning | Missing | No maintenance-task model, API, or UI route was found. | Assignment, due dates, completion details, overdue tracking, and maintenance history are not implemented. |
| Management dashboard | Partially implemented | Overview counts and freshness timestamps are queried from tenant-scoped database records; the PostgreSQL API workflow test asserts equipment and open-breakdown counts. Empty state explicitly avoids fabricated readings. | No date/department/shift filters, historical reports, approved production KPIs, or exports. |
| Audit history | Partially implemented | Create/update/acknowledge actions append tenant-scoped audit rows with actor and entity identifiers. | No user-facing audit log, before/after diff, correction lineage, retention controls, or database-enforced append-only policy. |
| CSV/Excel/API/device ingestion | Missing | No import/export pipeline, ingestion event model, idempotency key, conflict queue, or failed-event handling was found. Manual production entries are explicitly sourced as `manual`. | Do not connect real equipment. Schema, validation, provenance, replay behavior, and authorization must precede connectors. |
| Industrial gateway and protocol connectors | Missing | `apps/gateway` contains only a safety/architecture placeholder. | No simulator, MQTT, OPC UA, or Modbus implementation; no real OT connection has been attempted. |
| Responsive web workflows | Partially implemented | Browser viewport smoke checked login, registration, overview, equipment, production, breakdown, and handover pages at 1440, 768, and 390 CSS-pixel widths. All returned HTTP 200, had no horizontal document overflow, and produced no page exceptions. | This is viewport emulation and route smoke only—not device QA, user acceptance, full data-entry E2E, keyboard audit, or automated accessibility testing. |
| Loading, error, and empty states | Partially implemented | Query loading/error/empty states and dashboard API-unavailable/empty states exist. | Retry behavior and error handling are not covered by automated UI tests; one sign-out and several navigation behaviors have not been tested end-to-end. |
| CI | Implemented but unverified on GitHub | Workflow provisions PostgreSQL 17, creates the restricted application role, applies migrations with the migration URL, and runs API/RLS tests plus web lint/build. The setup script and full PostgreSQL-backed test command were verified locally; the two latest recorded GitHub runs before these workflow changes passed. | No GitHub Actions run of the updated workflow yet; no dedicated browser, accessibility, backup, or restore job. |
| Staging, production operations, and recovery | Partially implemented | Local PostgreSQL Compose service, health/readiness endpoints, migrations, and local configuration templates exist. | No staging/production configuration, TLS termination, structured application logging, error monitoring, automated backup, restore drill, or deployment rollback runbook. |
| Commercial and legal readiness | Missing | Product discovery, requirements, and customer interview materials exist. | No subscription/entitlements, support process, privacy policy, terms, customer onboarding service, or customer validation. No customers or savings are claimed. |

## Verification run

- API lint: `.venv\Scripts\ruff.exe check src tests migrations` — passed.
- API unit/integration plus PostgreSQL: `.venv\Scripts\pytest.exe -o addopts= -q` with `MILLOS_PG_TEST_URL` and `MILLOS_PG_ADMIN_TEST_URL` — **7 passed**, one upstream Starlette/httpx deprecation warning.
- Web lint: `npm run lint` — passed.
- TypeScript: `npx tsc --noEmit` — passed.
- Production build: `npm run build` — passed.
- Browser route/responsive smoke: 21 route/viewport checks across 1440, 768, and 390 widths — all pages returned 200, no horizontal overflow, no page exceptions.
- Fresh PostgreSQL migration probe: both migrations reached `ad81c4f13b2e`; restricted runtime role queried the migrated RLS-protected table. Disposable database was removed after the check.
- CI database bootstrap: `provision_ci_database.py` created/configured the restricted role locally; Alembic upgrade and the PostgreSQL-backed test suite then passed.

## Readiness conclusion

No cross-tenant access vulnerability was verified in the reviewed paths, and PostgreSQL RLS was tested under the restricted role. The current build is still an evaluation foundation, **not pilot-ready or production-ready**: email lifecycle, granular RBAC, approval/correction workflows, maintenance, imports/exports, automated browser E2E, accessibility, backups/restore, and deployment controls remain incomplete. The running local browser test used SQLite; it did not satisfy the requested full browser-to-PostgreSQL acceptance gate.
