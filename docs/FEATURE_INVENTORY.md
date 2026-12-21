# Feature Inventory

Statuses reflect evidence available in this workspace. `BROWSER_VERIFIED` means exercised through Chromium/Playwright against the real local API and PostgreSQL; it does not mean live-provider or production verification.

| ID | Feature | Implementation | Verification status | Evidence |
|---|---|---|---|---|
| AUTH-01 | Owner bootstrap/login/logout | Implemented | BROWSER_VERIFIED | `frontend/e2e/accounts.spec.ts`, `tests/test_accounts.py` |
| AUTH-02 | Invitations and private accounts | Implemented | BROWSER_VERIFIED | `frontend/e2e/accounts.spec.ts`, `tests/test_accounts.py` |
| AUTH-03 | Session listing/revocation/reauthentication | Implemented | INTEGRATION_VERIFIED / BROWSER_VERIFIED | `tests/test_sessions.py`, accounts browser test |
| CHAT-01 | Conversations, persistence, delayed history guards | Implemented | BROWSER_VERIFIED | `frontend/e2e/workflows.spec.ts`, `tests/test_workflows.py` |
| MEM-01 | Memory CRUD/search/export/expiry/scope | Implemented | BROWSER_VERIFIED | `frontend/e2e/workflows.spec.ts`, `tests/test_auth_memory.py` |
| PROJ-01 | Project scope and revision conflicts | Implemented | BROWSER_VERIFIED | `frontend/e2e/z-upgrade.spec.ts`, `tests/test_projects_modes.py` |
| SKILL-01 | Engineering briefing | Implemented | BROWSER_VERIFIED (fixture provider) | `tests/test_workflows.py`, `frontend/e2e/workflows.spec.ts` |
| SKILL-02 | Research to action and exact approval | Implemented | BROWSER_VERIFIED (fixture provider) | `frontend/e2e/workflows.spec.ts`, `tests/test_workflows.py` |
| SKILL-03 | Follow-through and scheduled execution | Implemented | BROWSER_VERIFIED / INTEGRATION_VERIFIED | `frontend/e2e/workflows.spec.ts`, worker tests |
| CON-01 | Scoped connections, validation, expiry, revoke | Implemented | BROWSER_VERIFIED (fixture provider) | `frontend/e2e/workflows.spec.ts`, `tests/test_provider_adapters.py` |
| ACT-01 | Approval lifecycle, receipts, uncertain reconciliation | Implemented | INTEGRATION_VERIFIED | `tests/test_workflows.py`, `tests/test_hardening.py` |
| JOB-01 | Durable schedules and budget backoff | Implemented | INTEGRATION_VERIFIED / BROWSER_VERIFIED | `tests/test_workflows.py`, `tests/test_hardening.py` |
| SANDBOX-01 | Code/browser sandbox containment | Implemented; gated | INTEGRATION_VERIFIED with fixtures; real gVisor BLOCKED | `tests/test_sandbox_*`, `frontend/e2e/sandbox.spec.ts` |
| NOTE-01 | Workspace notes and receipts | Implemented; filesystem or PostgreSQL | INTEGRATION_VERIFIED | `tests/test_workflows.py`, `tests/test_hardening.py` |
| DOC-01 | Document upload/validation | Implemented | INTEGRATION_VERIFIED / BROWSER_VERIFIED | `tests/test_document_intelligence.py`, `frontend/e2e/documents.spec.ts` |
| DOC-02 | Patram adapters and strict output parsing | Implemented | UNIT_VERIFIED (HTTP mock); live Patram BLOCKED | `tests/test_document_intelligence.py`, `patram_runtime/` |
| DOC-03 | Verification and ACCEPT/REVIEW/ABSTAIN policy | Implemented | INTEGRATION_VERIFIED | `tests/test_document_intelligence.py` |
| DOC-04 | Human review, corrections and audit history | Implemented | BROWSER_VERIFIED | `frontend/e2e/documents.spec.ts` |
| DOC-05 | Reproducible A/B/C evaluation harness | Implemented | INTEGRATION_VERIFIED with test double; live Patram BLOCKED | `tests/test_document_evaluation.py`, `commander/document_intelligence/evaluate.py` |
| VIS-01 | VisionPsy visual operator | Deferred by event timing | BLOCKED (opens 11 Jan 2027) | `hackathons/visionpsy/` |
| OPS-01 | Render blueprint and health checks | Implemented | NOT_RUN | `render.yaml`, `docs/deployment/RENDER_SETUP.md` |
