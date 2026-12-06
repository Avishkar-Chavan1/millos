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

## Security implementation status

This is a plan, not a security certification. Authentication, RLS, rate limiting, secure uploads, key rotation, penetration testing, external review, and backup restore have not been implemented or verified. Do not use real customer data until controls and legal terms are reviewed.
