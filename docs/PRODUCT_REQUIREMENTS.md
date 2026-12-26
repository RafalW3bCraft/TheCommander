# Product Requirements

## Authentication and accounts
- A first-time owner can bootstrap with the server-issued token and a password of at least 12 characters.
- Sessions are opaque, HttpOnly, SameSite cookies; writes require CSRF and exact Origin.
- Owners can view/revoke sessions, reauthenticate for sensitive operations and manage private invited accounts.
- Cross-owner IDs return 404; operator-only actions require operator role and recent reauthentication where configured.

## Assistant, memory and projects
- Conversations persist and survive refresh/restart; messages are associated with their run so queued future prompts cannot enter earlier context.
- Memory supports create, edit, delete, search, export, expiry and project/owner scope. Explicit memory wins over inferred memory for the same key.
- Projects isolate conversations, runs, schedules and memory; deletion is blocked while retained records exist.

## Tools, research, GitHub and approvals
- Ask mode exposes no tools; Plan/Research expose read-only tools; Automate retains workflow authority; Build/Review fail closed.
- Research cites only persisted evidence URLs from the current run.
- GitHub writes require an exact argument hash, configured repository, current connection revision and unexpired single-use approval.
- Lost write responses become `uncertain`; reconciliation is read-only and never blindly repeats a write.

## Background execution
- Schedules dispatch without a browser and survive worker restart.
- Missed intervals coalesce; a spent daily budget defers rather than spinning.
- Expired leases recover bounded attempts; executing writes remain reconcilable.

## Deployment and operations
- Container binds to `$PORT`; Render blueprint defines web, run worker and PostgreSQL.
- Notes can be stored in PostgreSQL so web and worker do not require a shared disk.
- Production requires exact HTTPS `APP_ORIGIN`, secure cookies, secret environment values and no committed credentials.
- Existing DNS email records (MX/SPF/Zoho verification) must be preserved during `netzah.tech` configuration.
