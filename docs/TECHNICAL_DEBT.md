# Technical debt register

**Updated:** 10 December 2026. Priority is a proposed release order, not a validated customer preference.

| Priority | Item | Consequence | Exit evidence |
|---|---|---|---|
| P0 | Incomplete endpoint and department RBAC | Unauthorized action within a mill | Explicit permission matrix; negative tests per role and endpoint. |
| P0 | No verified backup/restore | Operational data loss may be unrecoverable | Restore into isolated database; integrity and timed recovery report. |
| P0 | No production auth lifecycle/abuse controls | Accounts cannot be safely invited or recovered | Invite/verify/reset flows, throttling and security tests. |
| P1 | Partial breakdown/handover state machines | Ambiguous ownership and correction trail | Recipient/assignee identity, transitions, audit and tests. |
| P1 | Maintenance absent | MVP promise incomplete | Work-order model/API/UI with lifecycle tests. |
| P1 | No browser-to-PostgreSQL E2E | UI workflow regressions may escape | Two-tenant operational browser scenario in CI. |
| P1 | No approved metric/shift catalog | Reports could be misleading | Mill-signed definitions, unit and timezone validation. |
| P2 | No imports/exports or offline queue | Double entry and weak connectivity persist | Idempotent ingest, conflict visibility, secure export tests. |
| P2 | No observability/staging | Support and release recovery weak | Logs, alerts, staging and rollback rehearsal. |

The prior local browser run left a synthetic signup pending cleanup when PostgreSQL connectivity timed out. Identify by the recorded synthetic identity before deleting; never use broad tenant deletion.

The 10 December first permission fix limits shift-report creation to production-entry roles and adds a maintenance-only negative test. Recipient-specific acknowledgement and department scope remain open.
