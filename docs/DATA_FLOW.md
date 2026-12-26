# Data Flow

- **Browser → API**: same-origin JSON with session cookie, CSRF header and exact Origin check. JSON requests retain the 64 KiB cap.
- **PostgreSQL**: authoritative owner-scoped records for accounts, sessions, projects, conversations, messages, memory, connections, runs, schedules, events, evidence, actions, usage, sandbox records, notes.
- **Run worker**: claims queued runs, executes model/tool steps, persists events and evidence, and recovers expired leases. External writes are serialized with owner advisory locks and require exact approval.
- **Notes**: local filesystem by default; PostgreSQL `notes` table when `DATABASE_NOTES=true` for multi-service deployments.
- **SSE**: authenticated run-event replay for progress notifications; ordinary typed GET remains authoritative.
