# Backup and Restore

## Render PostgreSQL
1. Confirm the approved Render plan's backup/PITR entitlement.
2. For an offsite logical backup, run `pg_dump` from an authorized maintenance job or local client using the Render connection string over TLS.
3. Store dumps encrypted; keep `ENCRYPTION_KEY` separate from the database backup.
4. Restore into an isolated database first with `pg_restore --no-owner --no-acl`.
5. Verify accounts, encrypted connections, memory, notes, receipts and document records before cutover.

## Notes
- With `DATABASE_NOTES=true`, notes are included in the PostgreSQL backup.
- With filesystem notes, back up `WORKSPACE_ROOT` separately and never overwrite existing volumes during restore.
