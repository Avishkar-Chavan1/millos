# Security baseline and threat model

## Assets

Tenant operational data; employee identities and notes; supplier/farmer data if later introduced; machine identifiers/readings; credentials and integration keys; audit history; availability of reports and handover workflows.

## Threats and controls

| Threat | Required controls |
|---|---|
| Cross-tenant IDOR or query leak | Derive tenant from authenticated membership; permission checks; composite FKs; RLS; explicit multi-tenant tests. |
| Stolen credentials/session | Modern password hashing or trusted identity provider; secure/HttpOnly/SameSite cookies or short-lived token strategy; MFA for privileged roles; revocation. |
| Malicious import/file | Size/type limits; parse in isolation; formula injection-safe exports; malware scanning when file storage is added; quarantine errors. |
| Forged/replayed telemetry | Service identity, TLS, signature/credential rotation where supported, timestamp bounds, idempotency, replay detection, retained failed events. |
| Privilege escalation/support misuse | Server-side RBAC, least privilege, time-bound audited support access, approval and reason capture. |
| Secrets exposure | Secret manager in deployed environments; env files ignored; redaction in logs; rotation procedure. |
| Abuse/DoS | Rate limits, bounded pagination/payloads, timeouts, monitoring, backups and restore drills. |
| OT lateral movement/unsafe control | No inbound plant access, outbound-only authenticated gateway, read-only adapters, network segmentation, allow-listed data points; no control commands. |

## Observed implementation status — 7 December 2026

This is not a security certification. See [`docs/feature-verification-matrix.md`](docs/feature-verification-matrix.md) for per-feature evidence and scope.

- Authentication currently includes Argon2 password hashing, registration, login, `/me`, and expiring JWTs. Password recovery, email verification, invitations, MFA, rate limiting, and server-side token revocation are not implemented.
- Tenant context is resolved from authenticated membership. PostgreSQL RLS is enabled and forced on tenant-owned tables. Selected cross-tenant API reads and writes were tested with two synthetic tenants using the restricted `millos_app` role; this is not exhaustive endpoint coverage.
- `millos_app` is not a superuser, database/role creator, or `BYPASSRLS` role and lacks `CREATE` on `public`. Alembic now supports a distinct migration-owner URL; that credential must not be supplied to the deployed API service.
- The reviewed paths did not demonstrate an exploitable cross-tenant access path. This result is limited to the inspected code and tests and is not an independent penetration test or certification.
- Rate limiting, granular RBAC on every endpoint, secure file imports/exports, key rotation, external review, monitoring, and backup/restore remain unimplemented or unverified.

Do not process real customer data or claim production readiness until the remaining controls, legal terms, full authorization matrix, and independent review are completed.
