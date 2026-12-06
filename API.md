# API contract baseline

Base path: `/api/v1`. JSON, UTC timestamps in ISO 8601 with offset. OpenAPI generated from FastAPI once implemented. Tenant context is selected from the authenticated user's memberships, not accepted as authority from the request body.

## Error envelope

```json
{"error":{"code":"VALIDATION_ERROR","message":"Request could not be processed.","details":[]},"request_id":"..."}
```

Do not return stack traces or secrets. Use `401` unauthenticated, `403` unauthorized, `404` for missing/out-of-scope resources where concealment is appropriate, `409` conflicts, `422` input validation and `429` rate limit.

## Initial route groups (planned)

| Method / path | Purpose | Permission |
|---|---|---|
| GET `/health/live` | Process liveness | Public, no operational data |
| GET `/health/ready` | Dependency readiness | Public, coarse status only |
| GET `/me` | Principal and active memberships | Authenticated |
| POST `/tenants` | Create mill tenant | Authenticated bootstrap / eligible role |
| GET `/tenants/{tenant_id}/overview` | Dashboard overview | Membership resolved and dashboard permission |
| GET/POST `/equipment` | List/register equipment | View/manage equipment permission |
| GET/POST `/production-records` | List/create operational entries | View/create production permission |
| GET/POST `/breakdowns` | List/report breakdown | View/report breakdown permission |
| POST `/breakdowns/{id}/transitions` | Assign/update/close with audit | Transition-specific permission |
| GET/POST `/shift-reports` | List/create handover | View/create handover permission |
| POST `/shift-reports/{id}/acknowledgements` | Acknowledge assigned handover | Intended recipient/authorized manager |

Routes above are a contract plan, not implemented endpoints. Pagination will use bounded `limit` and opaque cursor; filters must be allow-listed. Idempotency keys required for import/ingestion and retryable creates.
