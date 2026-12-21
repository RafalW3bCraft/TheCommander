# Browser Test Report

## Baseline
- Chromium 1248 installed for Playwright 1.64.1.
- Baseline: 7 passed, 5 failed. Failures were stale status assertions and Axe accessible-name mismatches on voice controls.
- Fixes: matching accessible names, unique `useId()` help IDs, draft preservation, conversation polling guard, error recovery, sandbox race guards, expired connection handling and updated assertions.

## Current coverage
- `frontend/e2e/accounts.spec.ts`: invitations, private accounts, sessions, password rotation, mobile/desktop Axe.
- `frontend/e2e/workflows.spec.ts`: memory, connections, skills, approvals, schedules, delayed responses, conversation switching, settings, privacy and revoked inference.
- `frontend/e2e/z-upgrade.spec.ts`: project scope, stale revisions, safe Markdown and memory index states.
- `frontend/e2e/sandbox.spec.ts`: sandbox evidence, approval gating and export (offline UI mocks).
- `frontend/e2e/documents.spec.ts`: upload, test-double Patram read, ACCEPT/REVIEW, human correction, audit trail, export, mobile reflow and Axe.
- `frontend/e2e/policies.spec.ts`: policy access before and after sign-in, policy navigation, markdown table rendering, attribution, Axe and horizontal-overflow checks at 320, 375, 390, 412, 768, 1024, 1366, 1440 and 1920 px widths.
- `frontend/e2e/projects.spec.ts`: disposable project creation, blocked deletion when memory/index records exist, confirmed deletion of an empty project and default-project protection.
- `frontend/e2e/bootstrap.spec.ts`: first-time owner onboarding on a fresh schema, navigation of every page, provider connection setup/test, memory creation, fixture AI request, reload persistence, sign-out/sign-in persistence and Axe.

## Final local run

- **15 passed, 0 failed** in 3.7 minutes on Chromium 1248 (run under host load; worker status waits now allow 20 s).
- **15 passed, 0 failed** in 3.7 minutes on Firefox 157 (Playwright 1.64.1).
- **2 passed, 0 failed** first-time onboarding journey (Chromium + Firefox, isolated server/schema per browser, 1.0 minute).
- WebKit launch is blocked by missing host libraries (`libicu74`, `libjpeg-turbo8`); see `docs/evidence/webkit-blocker.txt`.
- Includes the new Documents upload → verify → review → correct → export journey and Axe checks.
- Evidence: `docs/evidence/browser-results.json`, `docs/evidence/browser-cross-browser-results.json`, `docs/evidence/browser-bootstrap-results.json`, screenshots under `docs/evidence/`, and `docs/evidence/test-results.json`.

## Production Docker image browser smoke

- Built the production multi-stage image, ran the API container plus a document-worker container against isolated PostgreSQL, and drove the app with Playwright Chromium.
- Verified pre-login policies and attribution, owner bootstrap, all 11 navigation pages, memory creation, document upload/processing (labelled test double → ABSTAIN), reload persistence and re-login persistence.
- Result: **ok**; 0 page errors, 0 server errors. Evidence: `docs/evidence/docker-browser-smoke.json` and `docs/evidence/docker-browser-*.png`.

## Production-mode HTTPS browser smoke (local self-signed)

- Ran the FastAPI app with `PRODUCTION=true`, `APP_ORIGIN=https://127.0.0.1:8443` and a self-signed certificate.
- Playwright Chromium verified response headers: `Strict-Transport-Security: max-age=31536000`, CSP `default-src 'self'; ... frame-ancestors 'none'`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store`.
- Verified `commander_session` is `Secure`, `HttpOnly` and `SameSite=Strict`.
- Verified owner bootstrap, memory creation, reload persistence, sign-out and sign-in persistence over HTTPS with 0 page errors.
- Evidence: `docs/evidence/production-https-smoke.json`.
