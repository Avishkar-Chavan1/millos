# MillOS MVP product requirements

**Status:** Engineering baseline; operational workflows still require mill validation.  
**Primary user:** Production/maintenance teams in a Maharashtra sugar mill.  
**Product posture:** Complement an existing ERP; manual-first, integration-ready; read-only plant connectivity.

## Problem and outcome

Mill teams may need a quicker, more visible way to capture production entries, report breakdowns, assign follow-up, and hand work across shifts. This is a hypothesis, not customer-validated fact. The MVP should make records traceable and show what is missing or stale without pretending to be official production accounting or a control system.

## MVP scope

1. Tenant signup/bootstrap for local evaluation; secure password hashing and expiring access token.
2. Mill membership and role validation on API requests.
3. Departments and equipment register.
4. Manual operational production record with required mill-defined shift label, event time, receive time, unit, source and approval state.
5. Breakdown report, assignment/status update, resolution notes and timestamps.
6. Shift report/handover with acknowledgement.
7. Role-aware overview from stored records; data status/freshness and clear empty states; no inferred official KPIs.
8. Audit rows for create/update/acknowledge actions.

## Explicitly deferred

Production PostgreSQL RLS deployment (local PostgreSQL RLS is verified; deployment hardening remains); email verification/password reset/invitations; mobile native client; offline conflict-safe sync; file imports; real ERP, PLC/DCS, OPC UA, Modbus or MQTT connections; billing provider; advanced analytics; production deployment; customer pilot and legally reviewed commercial documentation.

## User stories and acceptance criteria

| ID | User story | Acceptance criteria |
|---|---|---|
| AUTH-01 | As a mill owner, I create an evaluation mill account | Password is Argon2-hashed; tenant and owner membership created atomically; auth token expires; plaintext password never persists. |
| AUTH-02 | As a user with several mill memberships, I switch mills | Every selected mill ID is validated against active membership; inaccessible IDs reveal no tenant data. |
| EQUIP-01 | As an engineer, I register equipment | Tag unique per mill; optional department must belong to the same mill; tenant-scoped list only. |
| PROD-01 | As an operator, I enter a production measurement | API validates decimal and timezone-aware event time; preserves unit/source/receive time/status; no global formula assumed. |
| BRK-01 | As a worker, I report a breakdown | Equipment must belong to selected mill; report records author/category/timestamps/status. |
| BRK-02 | As maintenance, I assign and resolve a breakdown | Assignee is a member of same mill; resolution requires end time and notes; changes are audited. |
| SHIFT-01 | As a supervisor, I submit a handover | Shift boundaries include timezone and end follows start; report and pending actions are retained. |
| SHIFT-02 | As a receiving worker, I acknowledge a handover | Acknowledgement time is retained and repeated acknowledgement is idempotent. |
| DASH-01 | As a manager, I view the operations overview | Counts come from tenant-scoped stored rows; no records yields an explicit empty state; KPI list remains empty until definitions approved. |
| SEC-01 | As a mill, I cannot see another mill's data | Backend rejects foreign tenant selection; filters always use server-resolved membership; RLS is separately tested on PostgreSQL before production. |

## Initial screen inventory

- Public landing and product story (planned; no unverified customers/results).
- Login and local-evaluation mill registration.
- Mill selector for authorized memberships.
- Operations overview with data freshness, empty state and current-shift context.
- Equipment list/create form.
- Manual production entry and record list.
- Breakdown list/report/detail with assignment and resolution.
- Shift handover list/create/detail/acknowledgement.
- Mill configuration: departments, users/memberships and roles (partial/deferred).
- MillOS support/admin console (deferred; support access must be audited and time-limited).

## Role and permission baseline

| Capability | Owner | Factory manager | Department manager | Chief engineer / engineer | Operator | Maintenance technician |
|---|---:|---:|---:|---:|---:|---:|
| Read overview/records in authorized mill | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Manage mill profile/users/roles | ✓ | ✓ | — | — | — | — |
| Manage department/equipment | ✓ | ✓ | scoped | ✓ | — | read |
| Create production entry | ✓ | ✓ | ✓ | ✓ | ✓ | — |
| Report breakdown | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Assign/update/resolve breakdown | ✓ | ✓ | scoped | ✓ | — | ✓ |
| Create/acknowledge handover | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

The table is a proposed baseline. Department-scoped permissions and recipient-specific acknowledgement are not fully implemented yet; the API must not be represented as satisfying this matrix until those checks and tests exist.

## Domain configuration gates

Before production roll-out, the mill must define metric keys, units, event timing, shift schedule including cross-midnight handling, approval transitions, downtime semantics, roles, required fields and correction policy. Recovery, availability, MTTR/MTBF and energy intensity are not part of this MVP until the mill's domain owner approves exact calculation rules and source data.
