# Changelog

## Unreleased — 10 December 2026

- Add equipment archive and production void actions with required reasons, actor/time attribution, tenant-scoped audit entries and production revision history. Preserve records; block archiving with open breakdowns and exclude archived/voided rows from overview counts/freshness.
- Add manager-facing archive/void controls with confirmation forms and hide archived assets from new breakdown selection.

- Deny suspended mills and unrecognized membership roles at tenant-context resolution; verify with local and restricted-role PostgreSQL API tests.
- Add request ID/status/duration JSON logs without request bodies or tokens.
- Specify POST on login and registration forms so early native submission cannot place credentials in a URL.
- Clarify production date/time validation and optional department guidance.
- Add a Chrome mobile-width synthetic workflow test covering two mills, equipment, production, breakdown and handover. It passed against the local SQLite API.
- Add a synthetic demo guide, staging configuration template, deployment runbook, and local PostgreSQL restore drill. The separate-database restore passed selected row-count, revision and forced-RLS checks; production recovery remains unverified.

## Unreleased — 7 December 2026

### Added

- Add role-restricted production approval and reason-required correction endpoints with entrant/reviewer attribution and tenant-scoped before/after revision history.
- Add role-aware production review and correction controls to the workspace, including visible entrant and approver names.

### Fixed

- Make tenant registration atomic when access-token creation fails, so a failed signup does not persist an account that cannot authenticate.
- Convert FastAPI validation-detail arrays into readable authentication form errors instead of rendering structured objects and crashing the React page.
- Allow Alembic migrations to use a separately configured migration-owner database URL while keeping the API's runtime URL restricted; reject production migrations when the separate URL is missing.
- Reject breakdown resolution timestamps that precede the recorded start time; normalize breakdown start/end values to UTC for reliable comparison.

### Verified

- Extend restricted-role PostgreSQL API coverage for production entry, breakdown resolution, handover acknowledgement, dashboard results, and cross-tenant access attempts.
- Confirm local PostgreSQL migrations reach `ad81c4f13b2e` and the API database role cannot create in the `public` schema.
- Configure CI to start PostgreSQL 17, provision the restricted test role, apply migrations, and run the RLS-backed API integration tests; local bootstrap/test execution passed.
- Verify production entry, approval, correction, and revision reads in the API suite and restricted-role PostgreSQL suite: 9 tests passed.
- Verify GitHub Actions run 3 for `efcd71e`: API and web jobs passed.

### Documentation

- Added an implementation-evidence feature matrix.
- Reconciled current build, testing, security, database, API, deployment, and traceability status. Mill/domain validation, pilot readiness, and production readiness remain unclaimed.

## Earlier baseline

- Preserved Phase 0–1 industry research and customer discovery materials.
- Established the initial application and operations implementation; see Git history and [`docs/feature-verification-matrix.md`](docs/feature-verification-matrix.md) for the current verified scope and limitations.
