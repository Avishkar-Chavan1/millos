# MillOS build plan and live task list

**Updated:** 7 December 2026  
**Execution mode:** incremental, evidence-backed. Production deployment, real mill data, and physical OT connections are explicitly out of scope until authorized.

## Repository audit (complete)

- Existing work: `docs/00` through `docs/04` covering initial workspace assessment, industry/competitor research, discovery preparation, plan, and traceability.
- No code, tests, migrations, dependencies, or previous commits.
- Available: Git, Node v24.21.0, npm 11.19.0, Docker CLI/engine, uv 0.11.23, Python 3.13.14 managed by uv.
- Missing/unavailable: Flutter, .NET SDK.
- Next.js official installation requirement is Node 20.9+; local Node meets it. Source: https://nextjs.org/docs/app/getting-started/installation.

## Milestones

| ID | Milestone | Gate |
|---|---|---|
| M0 | Audit and preserve research | Workspace inventory and tool constraints captured. **Complete.** |
| M1 | PRD, architecture, data/security/API contracts | Initial baseline documented; founder/customer domain review remains. **In progress.** |
| M2 | Runnable foundations | Next.js and FastAPI foundations scaffolded; lint/type/build and API checks underway. **In progress.** |
| M3 | Identity and tenant safety | Auth, mill creation/membership, role checks, PostgreSQL RLS and API cross-tenant tests pass locally. **Engineering slice complete; hardening remains.** |
| M4 | Core operations | Equipment, production with required shift label, breakdown reporting/status, shift reports/ack endpoints, dashboard and audit records implemented. **Partial; assignment workflow/ack identity need follow-up.** |
| M5 | Operational UX | Web operator workflows and freshness/empty states scaffolded; browser/mobile/accessibility checks remain. **Partial.** |
| M6 | Data integration | Approved import pipeline, validation, provenance, idempotency, conflict visibility and offline sync semantics. |
| M7 | Analytics/reporting | Only domain-approved calculations, source/quality visibility, exports and notification lifecycle. |
| M8 | Gateway prototype | Isolated simulator-first read-only adapters and store-forward behavior; no real plant connection assumed. |
| M9 | Verification/hardening | Automated test results, security review, backup/restore evidence, deploy readiness and limitations. |
| M10 | Pilot readiness | Real mill discovery and sponsor approval, agreed metrics, onboarding and support. |

## Current task queue

- [x] Audit repository and tools; preserve research.
- [x] Write initial PRD, architecture, ERD, API plan, security model, and test plan; founder/domain validation remains.
- [x] Scaffold web and API foundations with environment templates. Gateway remains a later phase.
- [x] Implement the initial tenant-safe operations slice; maintenance assignment, approvals, and offline sync remain.
- [x] Install/manage Python through uv and create dependency lock.
- [x] Run local PostgreSQL migration and RLS/API isolation verification.
- [ ] Finish frontend check run and update traceability with test IDs/results.

## Engineering rules

- No production credentials, data, or network access to mill equipment in this repository.
- Demo fixtures must be labelled synthetic at source and in the UI.
- Do not state RLS works until a PostgreSQL-backed test proves it under distinct roles/tenants.
- Do not implement disputed industrial formula definitions until a mill domain owner approves the data dictionary.
- Do not deploy, create external accounts, or incur paid services without explicit approval.
