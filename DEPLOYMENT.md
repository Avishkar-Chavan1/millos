# Deployment and operations status

No cloud project, staging environment, production credentials, or public deployment has been provisioned. Production deployment is not authorized by the project brief.

## Verified local foundation

- Docker Compose runs a local PostgreSQL 17 development service.
- Alembic migrations can use `MIGRATION_DATABASE_URL`, separate from the restricted API `DATABASE_URL`.
- API liveness and readiness endpoints exist.
- The restricted `millos_app` role is not a superuser, database/role creator, or `BYPASSRLS` role and cannot create in `public`.
- Local API/web build and selected PostgreSQL integration checks passed; see [`TESTING.md`](TESTING.md).

This is a local development foundation, **not** a production deployment configuration.

## Work still required before staging or a pilot

- Define separate staging/production configuration and network boundaries.
- Use managed PostgreSQL with TLS and least-privilege runtime credentials; keep migration-owner credentials out of the API service.
- Establish secure secret storage, rotation, and log redaction.
- Add structured logs, error/availability monitoring, resource limits, and alerting.
- Define backup frequency/retention, automate encrypted backups, and pass a restore drill.
- Document reversible migration strategy, rollback steps, and incident/support ownership.
- Verify privacy/legal requirements and customer-approved data processing scope.

Require founder approval before public deployment, creating external accounts, purchasing services, processing real customer data, or connecting to any mill equipment.
