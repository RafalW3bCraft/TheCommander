# Data Retention and Deletion

**Last updated:** 2026-12-21

## Defaults
- Active account, project, conversation, memory, note, schedule, run, approval and document records persist until deleted or the operator sets a retention policy.
- Sessions expire after 12 hours or are revoked.
- Rate-limit windows are short-lived; worker and document heartbeats are operational records.
- Backups follow the operator's schedule and retention policy.

## Deletion behavior
- Deleting a memory removes it from future active recall. Previous messages, run evidence and backups may still contain related text.
- Deleting a conversation removes active message history. Run records, saved notes, provider copies and backups may retain related content.
- Deleting a project is blocked while retained conversations, runs, schedules, memory, sandbox jobs or memory-index records reference it.
- Revoking a connection removes the stored credential and invalidates pending approval authority.
- Document originals, rendered pages, reads, checks, decisions and reviews are owner-scoped; deleting a document job removes its active records by cascade, subject to backups.
- Provider copies and backups require separate deletion or retention handling.

## Requests
Contact the deployment operator to request export or deletion. The operator should verify identity and document the response. Legal, security and backup retention exceptions must be documented.
