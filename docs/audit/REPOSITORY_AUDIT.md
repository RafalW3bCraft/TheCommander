# Repository Audit

## Structure
- `commander/`: FastAPI app, auth, accounts, memory, projects, preferences, connections, providers, inference, engine, broker, runs, schedules, worker, workspace, events, migrations, sandbox and document intelligence.
- `frontend/src/`: React/TypeScript UI, API client, generated OpenAPI types, Assistant, Memory, Skills, Settings, Activity, Account, Sandbox and Documents workspaces.
- `tests/`: 223 baseline tests plus new hardening and document intelligence tests.
- `scripts/`: startup, verification, packaging, live probes, evaluation, e2e server and sandbox preflight.
- `.agents/`: complete project-local ECC catalog (preserved, excluded from runtime images).
- `docs/`: architecture, operations, threat model, historical evidence and new audit/testing/deployment documentation.
- `patram_runtime/`: separate GPU runtime project for Patram 1.5.

## Architecture
React/Vite serves the UI; FastAPI serves the same-origin API and built frontend; PostgreSQL is authoritative; a separate worker executes runs/schedules; a separate document worker executes Patram jobs; the Patram GPU runtime is isolated behind a private HTTP contract.

## Technical debt and risks found
1. Owner advisory-lock wait inherited the 15-second statement timeout while model/provider calls could hold the lock longer.
2. Evidence was appended after context fitting, allowing deterministic `budget_exceeded` failures on realistic research output.
3. A retired/unknown skill in one due schedule could abort the whole dispatch transaction.
4. Cancellation/account disable could mark a run cancelled while an action was still executing, hiding an uncertain external write.
5. GitHub repository confirmation was case-sensitive while validation was case-insensitive.
6. Project deletion could hit retained memory-index tombstones or sandbox rows and return 503 instead of a clean conflict.
7. Migrations ran under the 15-second request timeout.
8. Frontend voice controls had accessible-name mismatches; polling cleared conversation messages every five seconds; sandbox polling had selection/response races; privacy copy overstated deletion behavior.
9. Notes used a local filesystem path that cannot be shared between separate Render services.
10. No Render blueprint, container `$PORT` handling or deployment runbooks existed.

## Historical / unused code
- Legacy Flask runtime is retired from the working tree under ADR-004 and preserved in Git history.
- `rebuild/personal-ai` is historical and was not merged blindly.
- Sandbox code remains gated; real gVisor/container execution was not run in this environment.
