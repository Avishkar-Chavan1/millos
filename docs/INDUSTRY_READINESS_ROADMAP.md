# Industry readiness roadmap

**Updated:** 10 December 2026. Milestones require evidence; dates and commercial outcomes remain uncommitted.

| Gate | Deliverable | Acceptance evidence |
|---|---|---|
| 0 — Repository truth | Inventory, matrix, debt/security register, baseline checks | Reproducible command results and Git checkpoint. |
| 1 — Critical safety | Complete RBAC, auth lifecycle, two-tenant coverage | Negative permission tests under restricted PostgreSQL role. |
| 2 — Core operations | Production, breakdown and recipient handover | Actor/history/state tests and browser-to-PostgreSQL E2E. |
| 3 — Maintenance/assets | Work orders, scheduling, assignment, equipment history | Lifecycle and overdue tests with synthetic data. |
| 4 — Reporting/data exchange | Approved reports, filters, authorized export/import | Definition signoff, reconciliation and isolation tests. |
| 5 — Reliability | E2E, accessibility, mobile device and load checks | Recorded pass/failure limits and fixes. |
| 6 — Operations | Staging, TLS, logs, backup, restore, rollback | Isolated restore and incident rehearsal. |
| 7 — Connectivity | Simulator and read-only gateway architecture | Buffer/retry/security tests; no plant link presumed. |
| 8 — Supervised pilot | One department, agreed problem and data handling | Sponsor, users, baseline and acceptance criteria. |
| 9–10 — Repeatable SaaS | Feedback fixes, onboarding, support and subscription controls | Repeatable implementation effort and actual paid renewal evidence. |

The next independent engineering task is the endpoint permission matrix and restricted-role tests. Field definitions, pilot scope and integration permissions require actual mill participation.
