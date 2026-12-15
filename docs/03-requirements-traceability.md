# MillOS requirements traceability

**Status:** Updated 7 December 2026 after repository implementation audit.
**Evidence source:** [`feature-verification-matrix.md`](feature-verification-matrix.md) is authoritative for implementation status and test scope. Customer/domain acceptance remains pending.

| Req ID | Requirement / boundary | Phase | Acceptance evidence | Verification evidence / status |
|---|---|---|---|---|
| GOV-001 | Separate verified facts, assumptions, hypotheses, and customer validation | 1 | Research ledger distinguishes each class | Research material exists; field validation not started. **Partial.** |
| GOV-002 | Do not claim customer validation without interviews | 1 | No fabricated customer statements/results; consented notes available | No interviews or customer claims are recorded. **Current boundary.** |
| GOV-003 | Maintain decision, risk, and known-issues registers | 0+ | Registers updated at each milestone | Research registers exist; engineering risks now live in build plan and feature matrix. **Partial.** |
| GOV-004 | Every product feature maps to verification | 2+ | Requirements link to acceptance cases and executed results | Feature matrix maps implementation to test evidence and gaps; a full case-level trace is not complete. **Partial.** |
| PROD-001 | Record production with configured units, shift, timestamps, source, status, and traceability | 2–4 | Manual create/list stores shift label, unit, source, event/receive timestamps, entrant identity, and review status | API and restricted-role PostgreSQL tests cover entry, attribution, approval, and correction reset. Browser-to-PostgreSQL flow, filters, export, and mill-domain acceptance remain. **Partial.** |
| PROD-002 | Show freshness, missing entries, and data-quality warnings | 2–5 | Dashboard reports source/freshness and explicit empty/available state | Database-derived overview and empty state exist; selected API test asserts counts. No filters, approved KPIs, or data-quality warning rules. **Partial.** |
| PROD-003 | Review and correct production records with attributable history | 3–4 | Reviewer attribution, reason-required correction, correction lineage, and before/after history | Owner/manager/dept-manager review endpoints, self-approval denial, actor names, and tenant-scoped before/after revisions have API and restricted-role PostgreSQL test coverage; workspace controls are build-verified. No browser-to-PostgreSQL test or mill-domain acceptance yet. **Partial.** |
| MAINT-001 | Report breakdown against equipment and capture assignment/status | 2–4 | Requester, asset, event time, assignee, and status transition recorded | Report/list/update APIs and selected restricted-role PostgreSQL lifecycle/isolation tests exist. No complete history or browser workflow. **Partial.** |
| MAINT-002 | Capture breakdown start/end, downtime, cause, and resolution trail | 2–4 | Mill-approved definitions, validated timeline, and correction audit | Start/end and resolution fields exist; no structured cause, downtime calculation, or full correction history. **Partial.** |
| MAINT-003 | Schedule and track preventive/corrective maintenance tasks | 3–4 | Assignment, due dates, completion details, and overdue tracking | No maintenance task model/API/UI found. **Missing.** |
| SHIFT-001 | Create handovers and track acknowledgement by intended recipient/shift | 2–4 | Report and acknowledgement persisted with recipient identity and time | Create/list/acknowledge endpoints and selected PostgreSQL tests exist; acknowledgement is not recipient-bound and responsibility assignment is absent. **Partial.** |
| ACCESS-001 | Configure roles per mill and department with least privilege | 2–3 | Server-side role matrix and cross-tenant access denial | Membership-derived tenant context and selected PostgreSQL RLS paths verified; role enforcement is incomplete across operations endpoints. **Partial.** |
| AUTH-001 | Support employee invitations, email verification, and password recovery | 2–3 | Secure token lifecycle, abuse controls, and expiry tests | None of these flows is implemented. **Missing.** |
| SYNC-001 | Offline entries retry safely; conflicts and failed sync are visible | 2–5 | Reconnect, duplicate retry, conflict, and lost-session scenarios | Not implemented. **Deferred.** |
| INT-001 | Use only authorized documented APIs or approved imports | 2,5 | Signed scope, provenance, mapping, reconciliation, failure handling | No connector/import pipeline exists; no real integration is authorized or claimed. **Boundary / missing implementation.** |
| SAFE-001 | No safety-critical machinery control | All | No control commands or write paths to PLC/DCS/machinery | API description has no machine-control endpoints; no real equipment connection has been attempted. **Boundary maintained.** |
| DATA-001 | Use synthetic demo records clearly labelled; protect customer data | 3+ | Synthetic source tagging; tenant access, retention, and export controls | Tenant isolation is partially tested; comprehensive retention/export/privacy controls remain. **Partial.** |

## Added disposition requirements — 10 December 2026

| Req ID | Requirement | Verification evidence / status |
|---|---|---|
| PROD-VOID-001 | Void incorrect production without deleting history; require reason, actor, time and before/after revision; block later approval/correction | Local SQLite and restricted-role PostgreSQL API tests plus mobile Chrome flow passed. Mill policy approval pending. **Verified locally.** |
| EQUIP-ARCH-001 | Archive equipment with reason/actor/time; retain history, block when breakdowns remain open, and prevent new breakdowns | Local SQLite and restricted-role PostgreSQL API tests plus mobile Chrome flow passed. Mill policy approval pending. **Verified locally.** |

## Daily view requirements added 12 December 2026

| Req ID | Requirement | Test |
|---|---|---|
| DAILY-001 | Date/shift selection, seven stages, saved reading and reload | synthetic mobile workflow keeps two mills separate |
| DAILY-002 | Missing/zero cane makes recovery unavailable, same-window ratio | test_daily_shift_readings_and_downtime |
| DAILY-003 | Overnight window, clipped overlapping downtime counted once | test_daily_shift_readings_and_downtime |
| DAILY-004 | Explicit equipment/breakdown/handover links and unlinked state | test_daily_shift_readings_and_downtime and synthetic mobile workflow |
| DAILY-005 | Tenant-scoped reads/writes and production entry permissions | test_daily_shift_readings_and_downtime |
| DAILY-006 | Responsive mobile view, stage selection and follow-up inspection | synthetic mobile workflow keeps two mills separate |
| DAILY-007 | Synthetic local demo saved through authorized API calls | scripts/demo_daily.py manually executed against a separate SQLite database |

See daily-mill-view.md for commands, metric definitions, decisions and limits. Domain acceptance remains pending.

## Governance rule

Statuses are **Verified**, **Partial**, **Missing**, **Deferred**, or **Boundary**. “Verified” requires reproducible evidence at the stated scope; domain-dependent behavior also requires mill-domain approval. Planning documents do not count as implementation. Any production calculation requires approval of its definition, unit, source, timing, rounding, exceptions, and reconciliation before code and tests are accepted.
