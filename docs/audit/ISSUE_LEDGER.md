# Issue Ledger

| ID | Severity | Area | Status | Root cause | Correction | Regression evidence |
|---|---|---|---|---|---|---|
| TC-101 | P1 | Owner lock | Fixed | `owner_lock` inherited 15s statement timeout during slow model/provider calls | Dedicated 120s lock connection; migrations use 300s/60s | `tests/test_hardening.py::test_owner_lock_waits_for_existing_session_lock` |
| TC-102 | P1 | Evidence context | Fixed | Evidence appended after context fitting | Reserve evidence budget and recursively bound payload | `test_large_evidence_is_bounded_before_inference` |
| TC-103 | P1 | Schedules | Fixed | Unknown skill raised inside dispatch transaction | Quarantine bad schedule per row and increment revision | `test_bad_schedule_is_quarantined_without_blocking_valid_schedule` |
| TC-104 | P1 | Cancel/disable | Fixed | Cancel marked run cancelled while action executing | Executing actions become `uncertain`; run stays reconcilable | `test_cancel_while_action_executing_keeps_uncertain_reconciliation` |
| TC-105 | P1 | GitHub writes | Fixed | Confirmation compared repository casing strictly | Case-insensitive path verification; receipt keeps canonical URL | `test_mixed_case_github_repository_confirms_canonical_url` |
| TC-106 | P1 | Projects | Fixed | Retained index tombstones/sandbox rows caused FK 503 | Retained-table conflict check + FK handler returns 409 | `test_project_delete_reports_conflict_for_retained_index_tombstone` |
| TC-107 | P1 | Migrations | Fixed | Migration connection inherited 15s timeout | Dedicated 300s statement / 60s lock timeout | `tests/test_hardening.py`, `commander/db.py` |
| TC-108 | P1 | Frontend voice | Fixed | Accessible names did not include visible text; duplicate help ID | Matching names, `useId()`, draft preservation | `frontend/e2e/workflows.spec.ts`, Axe |
| TC-109 | P1 | Browser polling | Fixed | Conversation messages cleared every 5s and TTS unmounted | Fetch on conversation/terminal status only; clear errors on recovery | `frontend/e2e/workflows.spec.ts` |
| TC-110 | P2 | Sandbox UI | Fixed | Out-of-order selection/decision responses | Selection version guard, disabled history while busy, terminal polling stop | `frontend/src/SandboxPage.tsx` |
| TC-111 | P2 | Dependencies | Fixed | `cross-spawn` and `vite` critical advisories | `npm audit fix`; audit reports 0 vulnerabilities | `frontend/package-lock.json` |
| TC-112 | P2 | Deployment notes | Fixed | Local disk cannot be shared between Render services | PostgreSQL note store via `DATABASE_NOTES=true` | `tests/test_hardening.py::test_database_notes_are_durable_and_exclusive` |
| TC-113 | P2 | Render | Implemented, not deployed | No blueprint / `$PORT` handling | `render.yaml`, dynamic port, worker services, health endpoints | `render.yaml`, `Dockerfile` |
| TC-114 | P1 | Patram live inference | Blocked | No authorized GPU / Hugging Face access in this environment | Real HTTP adapter + separate GPU runtime; test double clearly labelled | `tests/test_document_patram_live.py` (gated) |
| TC-115 | P1 | Render/DNS | Blocked | No Render credentials/authorization in environment | Blueprint + verified DNS state + cutover runbook | `docs/deployment/` |
| TC-116 | P1 | VisionPsy | Blocked by timing | Official development period is 11–17 Jan 2027 | Deferred implementation and handoff package | `hackathons/visionpsy/` |
| TC-117 | P2 | E2E CI | Fixed | Fast CI exceeded shared browser-owner 300/min API throttle | Configurable API limit; e2e server uses 5000/min, production default 300 | `tests/test_hardening.py`, GitHub CI rerun |
