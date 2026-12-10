# MillOS build plan and live task list

**Updated:** 7 December 2026  
**Execution mode:** incremental and evidence-backed. Production deployment, real mill data, paid services, and physical OT connections remain out of scope without explicit authorization.

## Current truth

The repository is an existing evaluation build, not a greenfield project. The code, tests, migrations, runtime, Docker configuration, CI, and documentation were inspected. The evidence-based status and exact limitations are in [`docs/feature-verification-matrix.md`](docs/feature-verification-matrix.md); that matrix is the source of truth when older planning documents differ.

The starting Git checkpoint for this audit was `0049e20798a24f780deb9a2e7a8e17540658c3e8` (`main`). Audit fixes and documentation updates are being prepared as one coherent checkpoint; they are not yet pushed.

## Milestones

| ID | Milestone | Current status |
|---|---|---|
| M0 | Preserve baseline research and existing implementation | Existing application and research preserved. |
| M1 | Establish repository truth and feature matrix | **Complete for the tracked checkout and local evaluation environment.** No customer/domain validation or production deployment is claimed. |
| M2 | Authentication and tenant security | **Partial.** Basic auth, tenant resolution, restricted PostgreSQL role, RLS, and selected two-tenant paths are tested. Email lifecycle, comprehensive RBAC, broad route coverage, and security hardening remain. |
| M3 | Production, breakdown, and handover workflows | **Partial.** Production entry, manager approval, reason-required correction, actor attribution, and revision history are implemented and covered by SQLite and restricted-role PostgreSQL API tests; the production UI exposes role-aware review/correction actions. Browser-to-PostgreSQL verification remains, as do breakdown lifecycle/history and recipient-specific handover acknowledgement. |
| M4 | Maintenance workflows | **Not started.** No maintenance-task model/API/UI exists. |
| M5 | Dashboard and reporting | **Partial.** Database-derived overview counts and freshness exist; operational filters, reports, and exports do not. |
| M6 | Import/export and data validation | **Not started.** No import, export, idempotency, conflict, or failed-event pipeline exists. |
| M7 | Responsive UX and browser QA | **Partial.** Route/viewport smoke passed; full workflow E2E, keyboard/accessibility, and device testing remain. |
| M8 | Staging and operational infrastructure | **Local development only.** Compose PostgreSQL, migrations, health/readiness endpoints, and templates exist; staging, TLS, monitoring, backups, restore, and rollback evidence do not. |
| M9 | Simulator-first gateway | **Not started.** No simulator or protocol connector exists. |
| M10 | Controlled pilot | **Blocked.** Requires completion of critical workflows, security and restore evidence, mill validation, and explicit sponsor/founder approval. |

## Current task queue

### Follow-up requested 10 December 2026

- [x] Add audited equipment archive and production void actions with required reasons, role/tenant checks and local browser coverage. Records remain visible as archived/voided.

- [x] Deny requests for suspended mill tenants and test that a second mill remains accessible.
- [x] Clarify production date/time entry; departments remain configurable from Equipment.
- [x] Draft synthetic demo and restore/staging runbooks; add request ID, status and duration logging without bodies or tokens.
- [ ] Complete all server-side role and department permissions with two-mill restricted-PostgreSQL tests.
- [x] Run a local PostgreSQL `pg_dump`/`pg_restore` drill into a separate database with row-count, revision and RLS checks.
- [ ] Stage services with TLS, monitoring and managed backup automation; rehearse recovery there.
- [x] Complete the registration → production → breakdown → handover browser scenario at 390×844 against the local SQLite API; repeat under PostgreSQL and add role transitions before pilot readiness.
- [ ] Add configurable shift definitions, units and required field rules after mill workflow review.

- [x] Inventory implementation, migrations, tests, Docker, CI, and documentation.
- [x] Verify local API/web health and inspect SQLite and PostgreSQL state.
- [x] Run API, PostgreSQL, frontend, build, and browser viewport checks; record limits.
- [x] Create the feature verification matrix and reconcile contradictory status documentation.
- [x] Separate migration-owner credentials from the restricted application database URL.
- [x] Make registration atomic when authentication-token creation fails and add a regression test.
- [x] Expand restricted-role PostgreSQL tests for production, breakdown resolution, dashboard, and handover paths.
- [x] Configure CI to provision PostgreSQL, apply migrations with the migration URL, and run restricted-role API/RLS tests; GitHub Actions run 3 for `efcd71e` passed both API and web jobs.
- [ ] Complete invitation, email verification, password recovery, and authentication abuse controls.
- [ ] Define and enforce a server-side role/permission matrix on every operations endpoint.
- [x] Implement production entry/review/correction attribution and revision history; API and restricted-role PostgreSQL tests pass.
- [ ] Complete breakdown lifecycle/history and recipient-specific handover acknowledgement.
- [ ] Implement maintenance, reporting filters, and secure import/export before claiming those workflows.
- [ ] Add automated browser-to-PostgreSQL E2E and accessibility testing.
- [ ] Establish backup/restore drills and staging/rollback procedures before pilot consideration.

## Engineering and release rules

- Preserve existing code and keep changes scoped to the current milestone.
- No production credentials, real customer/process data, paid accounts, or network access to mill equipment without explicit authorization.
- Demo fixtures must be synthetic and clearly labelled.
- Do not infer industrial calculations or domain workflows; obtain mill-domain approval for definitions and units.
- Do not call MillOS pilot-ready or production-ready based on a successful build or a narrow test suite.
- Keep manual and machine-originated records distinct. No real OT connection without customer authorization; initial connectivity must be read-only.
- Every milestone must update `CHANGELOG.md`, `BUILD_PLAN.md`, `TESTING.md`, and the feature matrix with evidence and unresolved risks.
