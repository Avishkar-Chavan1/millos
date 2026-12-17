# Workspace persistence

Registration creates a database `User`, a `Tenant` (workspace) and an owner
`Membership(user_id, tenant_id)` in one transaction. Unique user email and membership
constraints prevent duplicate registration records. Workspaces are not stored in
React state or browser storage. Existing records and IDs require no migration.

## Diagnosis

The previous landing-page action always opened registration, and login/register did
not restore an authenticated account. Both cookies expired after 30 minutes. Missing
selection cookies sent users from `/workspace` to `/select-mill`, which redirected
single-mill accounts back without repairing the cookie. Backend/network failures
were sometimes swallowed. Relative SQLite URLs and different ad hoc database overrides
could also cause different startup commands to open different databases.

## Restoration

`GET /api/v1/workspaces/me` authenticates the user independently of a selected mill.
It selects only that user's active memberships, accepts an authorized selected ID,
and otherwise chooses the oldest available workspace as a deterministic default.
It returns `{workspace: null}` only when no active membership exists. Suspended mills,
expired authentication and network/server errors are not treated as missing workspaces.

The browser restores authentication from its HttpOnly persistent cookie, checks the
database and repairs the selected-workspace cookie through `/api/auth/restore`.
A full document navigation is intentional: a route-handler cookie update must complete
before Next.js renders the workspace. Restoration has a loading state; failures show
a retry screen and do not create anything. Opening home, login or registration while
signed in restores the existing workspace. Logout clears authentication and selection
cookies without deleting database records.

Only a confirmed empty workspace response permits `/create-workspace`. Its authenticated
POST `/api/v1/workspaces/me` returns the existing default when one exists and serializes
creation per user to prevent duplicates. No initialization hook creates or clears records.

Local development uses a 30-day session (configurable with `DEVELOPMENT_SESSION_DAYS`,
capped at 30). Production retains its existing short `ACCESS_TOKEN_MINUTES` policy.
An old expired 30-minute session requires signing in once with the existing account,
never registering again. Keep `JWT_SECRET` unchanged across restarts. Use the same host
in the browser: cookies for localhost and 127.0.0.1 are separate.

## Database startup

The API loads `apps/api/.env` independent of working directory. Relative SQLite paths
resolve against `apps/api`; an existing repository-root file is retained when it is
the only matching file. Ambiguous duplicate files require an explicit absolute URL.
Non-test in-memory SQLite URLs are rejected. API and Alembic share this resolution.

This checkout contains both `millos-dev.db` and `process-browser-test.db` from earlier
runs. They are distinct databases, not disposable session storage. Neither is deleted
or merged by this fix. Use the same DATABASE_URL and MIGRATION_DATABASE_URL every time;
changing the configured database intentionally opens a different collection of accounts.
Normal startup should use the saved `.env`, not a temporary test-database override.

Docker Compose declares the named `millos-postgres` volume at `/var/lib/postgresql/data`.
Normal `docker compose restart` and `down`/`up` preserve that volume. `down -v` explicitly
deletes it and is not part of the startup flow. Tests were run against file-backed SQLite;
the Docker volume configuration was inspected, not restarted against user data.

## Verification

The persistence browser test creates an isolated file-backed database and uses a real
persistent Chromium profile. It checks registration, refresh, missing selection cookie,
browser close/reopen, frontend restart, backend outage/restart, an authenticated visit
to registration, logout/login and a final count of exactly one workspace. It starts
its own services on ports 3101/8101 and does not touch the application's local database.

Run from apps/web: `npm run test:e2e -- workspace-persistence.spec.ts --workers=1`.
API tests also cover tenant isolation, idempotent workspace creation and stable SQLite
path resolution across launch directories.
