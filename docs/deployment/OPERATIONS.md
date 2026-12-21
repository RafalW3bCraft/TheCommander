# Operations

See also `docs/OPERATIONS.md` for local Compose, backup drills and legacy import.

## Startup
- Local: `cp env.release.example .env`, then `./scripts/start.sh` (Docker Compose with PostgreSQL, API, run worker and document worker).
- Render: deploy `render.yaml` after owner approval; pre-deploy runs `python -m commander.cli migrate`.

## Health
- `/health/live` — process alive.
- `/health/ready` — database reachable (and sandbox runner when enabled).
- `/health/worker` — run-worker heartbeat freshness.
- `/api/worker` — authenticated worker status.
- Document status: `GET /api/documents/status`.

## Incidents
- Provider outage: runs fail visibly; no silent fallback.
- Worker restart: leases recover bounded attempts; executing writes become `uncertain` and require read-only reconciliation.
- Patram outage: document jobs fail; they do not become ABSTAIN.
- Database failure: API returns 503; check Render logs and restore from backup if needed.
- Domain issue: restore prior DNS values and verify TLS/cookies.
