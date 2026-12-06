# MillOS architecture (initial baseline)

## Decisions

- Begin with a modular monolith: Next.js client, versioned FastAPI API, PostgreSQL data store, Alembic migrations. A separate gateway project is isolated and deferred until the API/data model is sound.
- Tenant context comes from authenticated membership, never an untrusted request tenant ID. Every tenant-owned row has `tenant_id`; tenant-scoped foreign keys and indexes are required.
- PostgreSQL RLS is defense in depth, with transaction-local tenant context and a restricted application DB role. Migrations use a separate owner role. RLS behavior must be verified on PostgreSQL; SQLite tests cannot prove it.
- All manual/import/device-origin data records preserve source, event time, receive time, unit, quality and audit trail. Conflicts retain both records and become visible exceptions.
- Browser clients never connect directly to the database or industrial network. Gateways initiate authenticated outbound connections only.
- Initial telemetry is read-only. No command/write path to PLC, DCS, or safety system.

## Trust boundaries

1. Browser/mobile client → TLS API (untrusted input).
2. API → PostgreSQL (least-privilege application role; tenant context set per transaction).
3. Optional import/gateway → ingestion endpoints (authenticated service identity, validation, idempotency, audit, quarantine on invalid payload).
4. Support staff → audited, time-limited support access (not implemented yet).

## Proposed repository structure

```text
apps/
  web/       Next.js app, design system, role-oriented responsive screens
  api/       FastAPI routes, domain services, persistence, migrations
  gateway/   Future isolated edge agent and protocol adapters
docs/        Research, product, security, deployment and QA records
```

## Request flow

The API authenticates the principal, resolves active tenant membership from the database, checks permission, opens a transaction with tenant context, performs constrained operations, appends audit history, and returns typed response schemas. API errors use a stable envelope and trace ID. Analytics are computed only from approved data definitions, with source/freshness/quality state attached.

## Resilience and operations (planned)

Local development uses Docker Compose for PostgreSQL once Docker Desktop is available. Production config will require managed PostgreSQL, encrypted object storage if needed, secret management, backups with restore verification, monitoring, and rollback. No cloud provider has been selected or provisioned.
