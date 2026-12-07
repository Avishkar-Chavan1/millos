# MillOS phased execution plan

This plan gates implementation on validated workflows. Estimates and timelines are intentionally omitted until access, team capacity, deployment requirements, and procurement context are known.

| Phase | Milestone | Acceptance criteria / evidence gate |
|---|---|---|
| 0 — Workspace and tools | P0-A Inventory | Workspace, tracked implementation, Git checkpoint, runtimes, and available local services inventoried. |
| 1 — Industry and discovery | P1-A Evidence brief | Public process/regulatory context and public competitor claims cited; fact/assumption/hypothesis distinction maintained. |
|  | P1-B Workflow validation | Interview and observation notes from real mill personnel, roles, current artifacts, pain frequency/severity, and consent/access boundaries. No fabricated validation. |
|  | P1-C Opportunity decision | Select, revise, or reject wedge using evidence; identify buyer, champion, users, system of record, and integration boundary. |
| 2 — Product definition | P2-A PRD/design | Signed MVP scope; workflows; stories and acceptance criteria; screen inventory; wireframes; data dictionary; permissions; API contracts; ERD; integration specs. |
|  | P2-B Traceability | Every requirement has a stable ID, owner/status, and one or more planned verification cases. |
| 3 — Backend/security foundation | P3-A Tenant-safe API | Migrations, auth, tenant isolation, RBAC, audit events, validation, error handling, backup/restore procedure; automated isolation and authorization evidence passes. |
| 4 — MVP interfaces | P4-A Operator flows | Usable responsive/web and agreed mobile client for production entry, breakdowns, work assignment/status, handover, acknowledgement, dashboards/reports; field workflow acceptance with mill users. |
| 5 — Integration/offline/analytics | P5-A Reliable sync | Offline queue and conflict/retry behavior specified and tested; authorized import/API connector with reconciliation and provenance; freshness/missing-data warnings. |
| 6 — QA/security | P6-A Release candidate | Unit/API/integration/UI/permissions/tenant/offline/migration/performance/security checks run; failures triaged and reproducible defects fixed; report retained. |
| 7 — Pilot readiness | P7-A Controlled pilot pack | Sponsor, authorized data scope, training/onboarding, support/escalation, rollback, backup restore evidence, monitoring, written pilot success measures, and legal/security review. No production cutover without explicit founder approval. |
| 8 — Commercial launch | P8-A Launch decision | Pilot evidence supports ROI and adoption; pricing, implementation/support economics, sales materials, privacy/terms review, and operating capacity approved. |

## Current milestone status

- P0-A: repository and local runtime inspection completed; current baseline checkpoint is `0049e20798a24f780deb9a2e7a8e17540658c3e8`.
- P1-A: initial evidence brief completed in [`02-industry-and-competitor-research.md`](02-industry-and-competitor-research.md).
- P1-B: discovery protocol and interview/observation templates prepared in [`04-customer-discovery-kit.md`](04-customer-discovery-kit.md); field execution not started and requires real mill access.
- P1-C: not started; depends on collected evidence and an opportunity decision.
- Application implementation exists and is partially verified; the current evidence and gaps are in [`feature-verification-matrix.md`](feature-verification-matrix.md).
- Local API/web, PostgreSQL migration/RLS paths, and viewport smoke checks were run. The browser test used SQLite and is not full browser-to-PostgreSQL E2E.
- No production deployment, paid service, real customer/process data access, or real equipment connection has occurred.

## Prioritization rule for MVP candidates

Score each observed workflow by user impact/frequency, measurable loss or delay, usability improvement, feasibility without control-system access, deployment/integration risk, and ability to prove a result in one season. Do not select a module solely because a competitor advertises it. Prioritize only when a named user and buyer confirm the workflow and the data owner agrees to its source and definition.
