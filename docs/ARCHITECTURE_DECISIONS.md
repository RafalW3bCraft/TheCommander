# Architecture Decision Records

## ADR-006 — Document Intelligence is additive and owner/project scoped
Document jobs, assets, reads, extractions, checks, decisions, reviews and events use separate tables with composite owner/project boundaries. Original assets and raw model output are preserved separately from normalized values and human corrections.

## ADR-007 — Separate document worker and GPU runtime
Patram 1.5 is a 7B BF16 vision-language model requiring roughly 20 GB+ VRAM. It is not loaded in the Render web/worker container. A separate `patram_runtime` service exposes a private bounded HTTP contract; the application worker handles verification and persistence.

## ADR-008 — Deterministic three-state routing
Every final total receives ACCEPT, REVIEW or ABSTAIN. No arbitrary confidence percentages are used. Infrastructure failures are job failures, not abstentions. Incorrect acceptance is reported explicitly.

## ADR-009 — PostgreSQL-backed notes for Render
Render persistent disks cannot be shared between web and worker services. `DATABASE_NOTES=true` stores notes in PostgreSQL; local filesystem storage remains the default for existing local workflows.

## ADR-010 — VisionPsy development window
The official VisionPsy page says projects must be built during 11–17 January 2027. Competition-specific implementation is deferred; the branch and handoff package remain additive and do not alter existing browser sandbox controls.

## ADR-011 — Render topology
Render uses one Docker web service, one run worker, one document worker and PostgreSQL. `SANDBOX_ENABLED=false`; custom domain configuration preserves existing MX/SPF/Zoho DNS records.
