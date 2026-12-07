# Changelog

## Unreleased — 7 December 2026

### Fixed

- Make tenant registration atomic when access-token creation fails, so a failed signup does not persist an account that cannot authenticate.
- Allow Alembic migrations to use a separately configured migration-owner database URL while keeping the API's runtime URL restricted; reject production migrations when the separate URL is missing.
- Reject breakdown resolution timestamps that precede the recorded start time; normalize breakdown start/end values to UTC for reliable comparison.

### Verified

- Extend restricted-role PostgreSQL API coverage for production entry, breakdown resolution, handover acknowledgement, dashboard results, and cross-tenant access attempts.
- Confirm local PostgreSQL migrations reach `ad81c4f13b2e` and the API database role cannot create in the `public` schema.
- Configure CI to start PostgreSQL 17, provision the restricted test role, apply migrations, and run the RLS-backed API integration tests; local bootstrap/test execution passed.

### Documentation

- Added an implementation-evidence feature matrix.
- Reconciled current build, testing, security, database, API, deployment, and traceability status. Mill/domain validation, pilot readiness, and production readiness remain unclaimed.

## Earlier baseline

- Preserved Phase 0–1 industry research and customer discovery materials.
- Established the initial application and operations implementation; see Git history and [`docs/feature-verification-matrix.md`](docs/feature-verification-matrix.md) for the current verified scope and limitations.
