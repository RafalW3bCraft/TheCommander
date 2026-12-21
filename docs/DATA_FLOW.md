# Data Flow

- **Browser → API**: same-origin JSON with session cookie, CSRF header and exact Origin check. The document upload route uses bounded multipart streaming; all other JSON requests retain the 64 KiB cap.
- **PostgreSQL**: authoritative owner-scoped records for accounts, sessions, projects, conversations, messages, memory, connections, runs, schedules, events, evidence, actions, usage, sandbox records, notes and document intelligence.
- **Run worker**: claims queued runs, executes model/tool steps, persists events and evidence, and recovers expired leases. External writes are serialized with owner advisory locks and require exact approval.
- **Document worker**: claims document jobs, renders pages, calls the Patram adapter, persists raw reads, normalized fields, checks and a decision. Infrastructure failures mark the job failed; they never become ABSTAIN.
- **Patram runtime**: separate GPU/private service. It receives one bounded image and one versioned prompt, returns raw text; the main application performs all parsing, verification, policy and persistence.
- **Notes**: local filesystem by default; PostgreSQL `notes` table when `DATABASE_NOTES=true` for multi-service deployments.
- **SSE**: authenticated run-event replay for progress notifications; ordinary typed GET remains authoritative.
