# Backup and restore runbook — development design

**Status:** local PostgreSQL development restore drill passed on 10 December 2026 using `scripts/verify_restore.ps1`. The archive was restored into a separate randomly named database; selected row counts, Alembic revision and forced RLS on equipment were checked. The disposable restored database was removed and its absence verified. This is not a managed-backup, retention, point-in-time recovery or production restore test.

## Required production design before a pilot

- Use a managed PostgreSQL service with encrypted scheduled backups and point-in-time recovery where available.
- Keep backup credentials separate from the restricted application role and migration owner. Restrict access, encrypt storage, define retention with the mill, and monitor backup failures.
- Restore into a separately named, access-restricted staging database; never overwrite the source database to test recovery.
- Record backup identifier/time, restore start/end, schema revision, row counts by tenant, integrity checks, and who approved the drill.
- Verify that the restored app can read authorized records under the restricted role and that mill B cannot read mill A data.
- Define recovery time and recovery point targets with the pilot sponsor before contractual claims.

## Local rehearsal checklist

1. Confirm the source is a disposable synthetic-data PostgreSQL instance and record its database name.
2. Produce a `pg_dump` custom-format archive using a dedicated backup role or admin development role. Store it outside the web-served tree.
3. Create a **new** disposable database for restoration. Verify its resolved name before any cleanup action.
4. Run `pg_restore` into that new database and apply only the roles/permissions intended for the restored environment.
5. Check Alembic revision, tenant/record counts, foreign keys and RLS policy status. Run the restricted-role two-tenant read test against the restored database.
6. Record pass/fail evidence in `TESTING.md`; remove the disposable restore database only after checking the exact target name and preserving the report.

Production backup automation, retention, access controls, and a staging restore drill remain release blockers.
