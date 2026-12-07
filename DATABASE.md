# Database design baseline

PostgreSQL is the target. UUID keys and timezone-aware timestamps are used. Tenant-owned relationships must have composite `(tenant_id, id)` uniqueness and foreign keys to prevent cross-tenant references. Application-level scoping and PostgreSQL RLS are both required.

## Target ERD (logical, not fully implemented)

```mermaid
erDiagram
  TENANT ||--o{ MEMBERSHIP : contains
  USER ||--o{ MEMBERSHIP : joins
  TENANT ||--o{ DEPARTMENT : configures
  DEPARTMENT ||--o{ PRODUCTION_LINE : contains
  DEPARTMENT ||--o{ EQUIPMENT : owns
  PRODUCTION_LINE ||--o{ EQUIPMENT : groups
  EQUIPMENT ||--o{ BREAKDOWN : experiences
  EQUIPMENT ||--o{ MAINTENANCE_TASK : scheduled
  TENANT ||--o{ SHIFT : defines
  SHIFT ||--o{ SHIFT_REPORT : records
  USER ||--o{ SHIFT_REPORT : authors
  TENANT ||--o{ PRODUCTION_RECORD : records
  SHIFT ||--o{ PRODUCTION_RECORD : attributes
  EQUIPMENT ||--o{ MACHINE_READING : reports
  TENANT ||--o{ AUDIT_LOG : audits
  USER ||--o{ AUDIT_LOG : acts
```

## MVP entities and important fields

| Entity | Key fields | Integrity/security notes |
|---|---|---|
| tenants | id, name, status, timezone, season config | Status controls access; timezone is IANA name. |
| users | id, email, password hash / identity subject, status | Never store plaintext credentials; normalize unique email. |
| memberships | tenant_id, user_id, role, department_id, status | Unique tenant/user; permissions are server-side and scoped. |
| departments / production_lines | tenant_id, id, name, active | Tenant-scoped unique names where appropriate. |
| equipment | tenant_id, id, tag, category, department_id, line_id, status | Composite FKs prevent assignment across tenants. |
| shifts | tenant_id, id, name, local start/end, effective dates | Cross-midnight semantics explicit; timestamps stored aware in UTC. |
| production_records | tenant_id, id, shift_id, department_id, metric key, value, unit, source, event_at, received_at, status | Metric definitions and units are configurable; no official calculations inferred. |
| breakdowns | tenant_id, id, equipment_id, reported_at, started_at, ended_at, category, notes, status, assigned_to | Preserve events and corrections; overlap policy awaits mill sign-off. |
| maintenance_tasks | tenant_id, id, equipment_id, assigned_to, due_at, status, completed_at | Workflow/status transitions audited. |
| shift_reports | tenant_id, id, shift_id, authored_by, body/structured entries, submitted_at | Acknowledgements tracked separately by recipient and time. |
| audit_logs | tenant_id, id, actor_id, action, entity type/id, occurred_at, request_id, diff metadata | Append-only application interface; no secrets in metadata. |
| integration events (future) | tenant_id, source, device/tag, message_id, event/receive time, value/unit/quality, processing state | Idempotency key; never silently discard; conflicts preserved. |

## Current migrated schema

The tracked migrations currently create `tenants`, `users`, `memberships`, `departments`, `equipment`, `production_records`, `breakdowns`, `shift_reports`, and `audit_logs`. Production uses a shift label rather than a configured shift entity. The following target entities are not present: production lines, maintenance tasks, machine readings, and ingestion events.

PostgreSQL tenant-owned tables have RLS enabled and forced. Selected tenant-aware keys and foreign-key checks are exercised by the PostgreSQL integration tests. `users` is a global identity table and does not have tenant RLS; identity exposure and the intended account-sharing model require further review.

Runtime API credentials and schema-migration credentials are separate configuration values: the API uses the restricted runtime role, while Alembic may use `MIGRATION_DATABASE_URL`. Never provide the migration-owner URL to a deployed API service.

The target ERD above is a design reference, not a description of the current database. Constraints, tenant-scoped indexes, role separation, audit retention/immutability, and deletion policy still require a complete schema and product review. Current schema/migration evidence and limits are summarized in [`docs/feature-verification-matrix.md`](docs/feature-verification-matrix.md).
