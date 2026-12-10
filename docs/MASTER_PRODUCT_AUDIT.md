# MillOS master product audit

**Date:** 10 December 2026. **Scope:** tracked local repository at `8ee13c0`; this is a code and local-test audit, not mill acceptance.

## Repository inventory

| Area | Observed state |
|---|---|
| `apps/web` | Next.js/TypeScript responsive web shell, auth, mill selection, overview, equipment, production, breakdown and handover routes. |
| `apps/api` | FastAPI, SQLAlchemy, Alembic, authentication, tenant resolution, operational endpoints and API tests. |
| `apps/gateway` | Design/safety placeholder only; no connector or simulator. |
| Database | PostgreSQL migrations, restricted application role, forced RLS policies, tenant-aware relationships on selected tables. |
| Delivery | Docker Compose development database and GitHub Actions API/web checks. No deployed staging/production environment. |
| Documentation | PRD, architecture, security, API, schema, discovery and verification notes. These are specifications, not proof of customer acceptance. |

## Product finding

The repository is an evaluation foundation. Production entry, manager review and correction have the strongest implementation and test evidence. Breakdown and handover flows remain partial. Maintenance, ingestion, exports, gateway, staging and recovery are absent. No mill personnel have validated fields, permissions, devices, data definitions or operational value.

The detailed feature-by-feature evidence and remaining gaps are in [FEATURE_VERIFICATION_MATRIX.md](FEATURE_VERIFICATION_MATRIX.md). The earlier [feature-verification-matrix.md](feature-verification-matrix.md) remains as the 7 December snapshot.

## Current baseline execution

On 10 December, Ruff passed and the baseline local API suite returned 7 passed and 2 PostgreSQL-only tests skipped. After a shift-creation role restriction and negative test, Ruff passed and the suite returned 8 passed and 2 skipped. Docker's Linux engine pipe was unavailable, so this run did not reverify RLS; the earlier CI result remains historical evidence. Web lint, TypeScript and production build passed. See `TESTING.md` for commands and limits.

## Highest-priority defects and decisions

1. **P0 — authorization policy:** several write endpoints still rely only on active membership. Define every role/action, department scope and receiving-shift identity, then enforce and test server-side.
2. **P0 — recovery:** no successful restore into a separate environment. A real-data pilot needs backup ownership, retention and restore evidence.
3. **P0 — authentication lifecycle:** production self-registration is disabled; invitation, verification, recovery and abuse controls are not implemented.
4. **P1 — operational completeness:** no maintenance tasks; breakdown history/acknowledgement and handover recipient identity are incomplete.
5. **P1 — browser workflow:** production review/correction passes API tests, but browser-to-PostgreSQL workflow completion is unverified.
6. **P1 — domain validation:** shift schedules, metrics, downtime and approval authority require a mill owner's documented definitions.

## Release position

Suitable for a controlled synthetic-data demo. Not approved for operational mill records or an unattended pilot. Real equipment connections and public deployment require separate authorization.
