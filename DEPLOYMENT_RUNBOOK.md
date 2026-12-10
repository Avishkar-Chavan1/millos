# Deployment runbook — staging preparation

**Status:** template only. No staging or production service has been deployed or verified.

1. Create isolated staging infrastructure and a managed PostgreSQL database after founder approval for any paid service. Use distinct credentials for the restricted runtime role and the migration job.
2. Supply secrets through the hosting platform's secret store. Use `deploy/staging.env.template` only as a key checklist. Never copy development passwords into staging.
3. Apply Alembic migrations from the migration job, then start the API and web services with HTTPS termination and a staging-only hostname.
4. Check `/health/live`, `/health/ready`, auth, two-mill isolation and the full browser workflow using synthetic records.
5. Configure structured log collection and alert on 5xx/error rate, database readiness, backup failures and exhausted storage. Request logs include ID, route, status and duration; they omit bodies, tokens and query strings.
6. Complete the separate-database restore rehearsal in `BACKUP_RESTORE_RUNBOOK.md` before any real operational data is used.
7. For rollback, redeploy the previous app image after confirming its schema compatibility. Schema rollback requires a reviewed migration plan and a verified backup; do not run destructive downgrade commands on customer data.

Release remains blocked until the staging deployment and recovery checks are executed and documented.
