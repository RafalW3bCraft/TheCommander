# Remediation Log

1. Inspected repository, branches, docs, tests, toolchain and environment.
2. Created additive branches; preserved `main` at `66dad75`.
3. Installed locked Python and Node dependencies; started isolated PostgreSQL 17.
4. Ran baseline verification: 217 backend tests passed, 6 skipped, 88.45% coverage; frontend build/lint passed; Playwright 7/12 with five real failures.
5. Fixed P1 backend issues: lock timeout, evidence context, schedule quarantine, executing-action reconciliation, canonical GitHub confirmation, project deletion conflicts, migration timeout, worker health, quoted citations, domain normalization and connection invalidation.
6. Fixed frontend P1/P2 issues: accessible voice names, unique IDs, dictation drafts, conversation polling, error recovery, sandbox races, account refresh guard, project refresh handling, privacy copy, sidebar reflow, API timeouts and expired connection handling.
7. Updated locked frontend dependencies; `npm audit` reports 0 vulnerabilities.
8. Committed product stabilization on `engineering/product-stabilization` (`18206d6`) and fast-forwarded `feature/patram-document-intelligence`.
9. Implemented migration `014_document_intelligence.sql`, contracts, normalization, arithmetic, verification, policy, preprocessing, adapters, pipeline, service, routes, worker and tests.
10. Implemented deterministic 60-document synthetic suite and A/B/C evaluation harness with explicit test-double disclaimer.
11. Added Documents workspace, upload/review UI and Playwright journey.
12. Added separate `patram_runtime` GPU project and gated live test.
13. Added PostgreSQL-backed notes, `render.yaml`, dynamic `$PORT`, health endpoints and deployment documentation.
14. Added VisionPsy deferral/handoff package without implementing competition-specific code before the permitted window.
