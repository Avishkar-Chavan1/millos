# Security gap analysis

**Updated:** 10 December 2026. This is a repository review, not a penetration test or certification.

## Controls present

- Argon2 password hashes, expiring signed access tokens and HttpOnly web auth cookies.
- Server membership resolution and selected role checks.
- PostgreSQL restricted runtime role with forced tenant RLS; selected two-tenant negative tests.
- Tenant-aware foreign keys on selected operational records; audit actions and production revisions.
- Active-tenant and recognized-role checks now deny suspended mills and unknown role strings; local and restricted-role PostgreSQL tests cover both. HTML auth forms use POST before hydration so passwords are not placed in query strings.

## Release blockers

| Gap | Risk | Verification required |
|---|---|---|
| Role checks are incomplete on create/acknowledge routes | Intra-mill privilege escalation | Complete role/action/department policy and negative tests. |
| Handover acknowledgement lacks recipient identity | An unrelated member may acknowledge | Bind intended recipient and actor; reject self/unassigned/foreign acknowledgements as policy dictates. |
| No invitations, verified email, recovery or login throttling | Account takeover/abuse and unusable production onboarding | Token lifecycle, single-use/expiry, rate-limit and audit tests. |
| No restore drill or production secret/TLS deployment | Data loss or credential exposure | Isolated restore, secret rotation and staging TLS review. |
| No export/file isolation tests | Potential cross-tenant disclosure when added | Restrict before implementing exports/uploads; two-tenant tests. |
| Global identity and all paths not exhaustively reviewed | RLS result may be overgeneralized | Route inventory, restricted-role tests, threat review. |

Do not grant the API migration-owner database credentials. Do not connect actual industrial networks before a separate authorized read-only design review.
