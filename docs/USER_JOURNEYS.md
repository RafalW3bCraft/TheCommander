# User Journeys

1. **New owner onboarding** — bootstrap with the server token, sign in, create a project, configure a connection, send a task, refresh and sign back in. Browser coverage: `frontend/e2e/accounts.spec.ts`, `workflows.spec.ts`.
2. **Real AI conversation** — create a conversation, queue a run, inspect the response, switch conversations, refresh and cancel. Local fixture coverage is automated; live provider coverage requires credentials.
3. **Persistent memory** — create a preference, verify it survives reload, edit it, confirm the correction, delete it and verify removal from active recall. Covered by `workflows.spec.ts` and backend tests.
4. **Research workflow** — run a research task, inspect persisted evidence URLs, prepare an issue, approve/reject, and verify no unauthorized write occurs. Covered with controlled transports; live GitHub write requires authorization.
5. **Project isolation** — create two projects, create scoped runs/memory, switch projects, reload and verify cross-project isolation. Covered by `z-upgrade.spec.ts` and backend tests.
6. **Scheduled operation** — create a schedule, close the browser, let the separate worker execute it, reopen and inspect activity, then edit/pause/delete. Covered by `workflows.spec.ts`.
7. **Approval workflow** — generate a proposal, inspect the exact preview, reject or approve, verify single-use protection, and reconcile an uncertain write. Covered by backend tests and browser tests.
8. **Document Intelligence** — upload a clean synthetic bill, run Patram/test-double processing, inspect ACCEPT, upload an inconsistent bill and verify REVIEW, correct a value with an audit trail, export evidence, and confirm persistence. Covered by `documents.spec.ts`.
9. **Visual Operator (VisionPsy)** — deferred until the published 11–17 January 2027 period; the resumable plan and safety design are in `hackathons/visionpsy/`.
10. **Failure recovery** — expired session, revoked connection, malformed provider output, budget exhaustion, worker recovery, invalid upload, duplicate review and cancellation are covered by controlled backend/browser tests.
