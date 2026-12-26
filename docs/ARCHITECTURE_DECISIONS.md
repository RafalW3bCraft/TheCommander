# Architecture Decision Records

## ADR-009 — PostgreSQL-backed notes for Render
Render persistent disks cannot be shared between web and worker services. `DATABASE_NOTES=true` stores notes in PostgreSQL; local filesystem storage remains the default for existing local workflows.

## ADR-010 — VisionPsy development window
The official VisionPsy page says projects must be built during 11–17 January 2027. Competition-specific implementation is deferred; the branch and handoff package remain additive and do not alter existing browser sandbox controls.

## ADR-011 — Render topology
Render uses one Docker web service, one run worker and PostgreSQL. `SANDBOX_ENABLED=false`; custom domain configuration preserves existing MX/SPF/Zoho DNS records.
