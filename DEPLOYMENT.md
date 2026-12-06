# Deployment and operations baseline

No cloud project, production credentials, or staging environment has been selected or provisioned. Production deployment is not authorized by the project brief.

Planned readiness work: Dockerized local development; separate staging/production configs; managed PostgreSQL with TLS, restricted network, least-privilege roles and RLS; secret manager; object storage only if required; health/readiness checks; structured logs and redaction; error/availability monitoring; scheduled encrypted backups; documented retention; restore verification; reversible migrations and rollback/runbook. Require owner approval before production cutover or paid infrastructure.
