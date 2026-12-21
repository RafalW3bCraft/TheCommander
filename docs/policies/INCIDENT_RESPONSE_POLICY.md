# Incident Response Policy

**Last updated:** 2026-12-21

1. **Detect:** monitor health endpoints, worker heartbeats, failed jobs, provider errors and security reports.
2. **Triage:** classify severity, affected owners/projects, data exposure and whether external writes are uncertain.
3. **Contain:** revoke sessions/connections, disable accounts, stop affected workers, preserve logs without exposing secrets, and avoid destructive changes.
4. **Recover:** restore from an isolated backup if needed, reconcile uncertain writes read-only, and verify database/worker health.
5. **Notify:** inform affected parties and authorities where required by law or contract; do not speculate about root cause.
6. **Review:** document timeline, root cause, corrective actions and regression tests.

Never blind-retry an uncertain external write. Never paste secrets, prompts or document contents into public incident channels.
