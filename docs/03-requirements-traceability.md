# MillOS requirements traceability — initial baseline

**Baseline:** Initial Phase 0–2 baseline with implementation evidence, updated 7 December 2026. Implemented statuses are limited to the behavior and local verification listed here; customer/domain acceptance is still pending.

| Req ID | Requirement / boundary | Phase | Acceptance evidence | Planned verification ID(s) | Status |
|---|---|---|---|---|---|
| GOV-001 | Separate verified facts, assumptions, hypotheses, and customer validation | 1 | Research ledger and interview evidence distinguish each class | DOC-001 review | In progress |
| GOV-002 | Do not claim customer validation without interviews | 1 | No fabricated customer statements/results; consented notes available | DOC-002 review | Open |
| GOV-003 | Maintain decision, risk, known-issues registers | 0+ | Registers updated at each milestone | DOC-003 review | In progress |
| GOV-004 | Every product feature maps to verification | 2+ | Requirement IDs link to acceptance cases and executed results | TRACE-001 completeness check | Open |
| PROD-001 | Record production report with configured units, shift, timestamps, source, status and traceability | 2–4 | Manual create/list API stores required shift label, source, event/receive timestamps and submission status; edit/approve/export and mill-approved definitions remain | `test_equipment_and_production_records_are_tenant_scoped`; PostgreSQL API isolation run; web production route build | Implemented (verified locally; domain approval pending) |
| PROD-002 | Show freshness, missing entries and data quality warnings | 2–5 | Dashboard indicates as-of/latest record timestamps and explicit empty/available status; configurable required-field/stale warnings remain | Dashboard route code review; web build; no dashboard behavioral test yet | Implemented (partially verified) |
| MAINT-001 | Report breakdown against configured machine registry and capture assignment/status | 2–4 | Requester, asset, event time, priority, assignee and status transition recorded | Breakdown APIs present; automated lifecycle/assignment test not yet added | Implemented (unverified/partial) |
| MAINT-002 | Capture downtime and resolution with source/approval trail; do not infer official totals | 2–4 | Mill-approved start/end semantics and audited correction | Unit/API/audit tests (TBD) | Proposed |
| SHIFT-001 | Create handover and track acknowledgement by intended recipient/shift | 2–4 | Shift report create/list and acknowledgement timestamp; recipient identity/authorization remains incomplete | Current automated coverage does not test handover lifecycle | Implemented (partial/unverified) |
| ACCESS-001 | Configure roles per mill and department with least privilege | 2–3 | Role checks and tenant isolation; department-scoped authorization matrix remains incomplete | `test_auth_and_tenant_isolation.py`; `test_postgres_rls.py`; 5 API tests passed locally on PostgreSQL | Implemented (partially verified) |
| SYNC-001 | Offline entries retry safely; conflicts and failed sync are visible | 2–5 | Reconnect, duplicate retry, conflict and lost-session scenarios documented | Not implemented | Deferred |
| INT-001 | Use only authorized documented APIs or approved imports | 2,5 | Signed scope, provenance, mapping, reconciliation and failure handling | Connector/API integration tests (TBD) | Boundary |
| SAFE-001 | No safety-critical machinery control | All | No control commands or write paths to PLC/DCS/machinery in product scope | Architecture/security review | Boundary |
| DATA-001 | Use synthetic demo records clearly labelled; protect customer data | 3+ | Seed data tagged synthetic; tenant access, retention and export controls reviewed | Security/privacy tests (TBD) | Proposed |

## Governance rule

Statuses: **Proposed**, **In progress**, **Implemented (unverified)**, **Verified**, **Deferred**, **Rejected**. “Verified” requires reproducible evidence and the relevant user/domain approval. Planning documents do not count as implementation. Any production calculation requires a domain owner to approve definition, unit, source, timing, rounding, exceptions, and reconciliation before code and tests are accepted.
