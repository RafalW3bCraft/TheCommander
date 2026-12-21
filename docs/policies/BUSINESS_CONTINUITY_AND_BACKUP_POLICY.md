# Business Continuity and Backup Policy

**Last updated:** 2026-12-21

- **Database:** use an approved managed PostgreSQL plan with backups/PITR, or run encrypted offsite `pg_dump` backups on a documented schedule.
- **Encryption key:** store `ENCRYPTION_KEY` separately from database backups. Losing it makes stored provider credentials unrecoverable.
- **Notes:** when `DATABASE_NOTES=true`, notes are included in database backups; otherwise back up `WORKSPACE_ROOT` separately.
- **Restore drill:** restore into an isolated database/volume first and verify login, connections, memory, notes, schedules, receipts and document records.
- **Worker recovery:** expired leases are recovered with bounded attempts; executing writes become `uncertain` and require read-only reconciliation.
- **Rollback:** keep the previous verified image/commit and matching backup; migrations are forward-only.
- **Testing:** record backup date, restore duration, verification result and operator.
