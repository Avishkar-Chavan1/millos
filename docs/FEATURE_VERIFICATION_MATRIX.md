# Feature verification matrix — current milestone

**Date:** 10 December 2026. Evidence is local code/tests and the recorded 7 December CI run. “Requires mill validation” applies to all operational definitions and usability claims.

| Feature | Status | Evidence / limit |
|---|---|---|
| Auth and tenant selection | Partial | Signup/login, JWT, membership resolution exist; email lifecycle, recovery and rate limiting absent. |
| PostgreSQL tenant isolation | Tested paths pass | Restricted app role and forced RLS; 12 local API tests passed with PostgreSQL available, including two-tenant paths. Coverage remains selective. |
| Server role policy | Partial | Selected write routes enforce roles; shift creation now denies maintenance-only role (local negative test passed); no complete endpoint/department matrix. |
| Equipment register | Tested API scope | Create/list and same-tenant department association; archive retains actor, time and reason, blocks open breakdowns and preserves history. Editing and richer asset fields absent. |
| Production entry/review/correction | Tested API scope, UI partially verified | Actor/reviewer and revision history; void with reason preserves the row and blocks further correction. Local browser archive/void flow passed on SQLite; no full browser-to-PostgreSQL completion or mill-approved metric catalog. |
| Breakdown | Partial | Report/list/update and time ordering; acknowledgement/history/closure approval absent. |
| Shift handover | Partial | Report/list/acknowledge; receiving-user identity and authorization absent. |
| Maintenance work orders | Missing | No model, API or UI. |
| Dashboard | Partial | Real stored counts/freshness; filters, quality rules and reports absent. |
| Offline and imports/exports | Missing | No queue, idempotent ingestion or export authorization. |
| Industrial gateway | Missing | Placeholder only; no simulator. |
| Responsive web | Partially tested | Chrome/Playwright 390×844 synthetic create/list flow passed on local SQLite; no physical device, accessibility audit or PostgreSQL browser E2E. |
| CI | Tested | Prior GitHub Actions API/web jobs passed; no browser/restore/security jobs. |
| Staging, backups, monitoring | Partial | Local Compose restore drill passed selected row-count/revision/forced-RLS checks; request JSON logging and staging template exist. No deployed staging, managed backups or monitoring. |
| Customer validation/commercial operations | Requires mill validation / missing | No interviews, customer, measured ROI, contract or subscription service. |

Classification is intentionally narrower than product completion. See [MASTER_PRODUCT_AUDIT.md](MASTER_PRODUCT_AUDIT.md) and [TECHNICAL_DEBT.md](TECHNICAL_DEBT.md).
