# Evidence Index

## Baseline and stabilization
- Baseline verification log: `/tmp/baseline-verify.txt` (217 passed, 6 skipped, 88.45% coverage).
- Baseline browser log: `/tmp/baseline-playwright.txt` (7 passed, 5 failed; Chromium 1248).
- Hardening tests: `tests/test_hardening.py`.
- OpenAPI and generated TypeScript: `docs/openapi.json`, `frontend/src/api-schema.d.ts`.

## Document Intelligence
- Backend tests: `tests/test_document_intelligence.py`.
- Evaluation tests: `tests/test_document_evaluation.py`.
- Gated live GPU test: `tests/test_document_patram_live.py` (skipped unless `RUN_PATRAM_GPU=1`).
- Test-double harness run: `hackathons/bharatgen/evaluation/fixture-run/` (clearly labelled, not model accuracy).
- Example fictional bills: `hackathons/bharatgen/examples/clean_bill.png`, `inconsistent_bill.png`.
- Browser journey: `frontend/e2e/documents.spec.ts`; screenshot `docs/evidence/documents-mobile.png` after final run.

## Dependency and security
- `npm audit --audit-level=high`: 0 vulnerabilities.
- `pip-audit --local --skip-editable`: no known vulnerabilities after locked upgrades.
- Secret scan: `scripts/scan_secrets.py` passed.

## Docker smoke
- `docs/evidence/docker-smoke.txt`: production image build, `$PORT`, health checks, run worker, document worker, upload and PostgreSQL notes.

## Production/deployment
- Render blueprint: `render.yaml`.
- Domain DNS inspection: `docs/deployment/DOMAIN_SETUP.md`.
- Production acceptance status: `docs/testing/PRODUCTION_ACCEPTANCE.md` (NOT RUN / BLOCKED).

## Final test evidence
Final backend/browser counts are in `docs/evidence/test-results.json` and `docs/testing/BROWSER_TEST_REPORT.md` after the final run.

## Policies, business and attribution
- Policy suite: `docs/policies/` (13 documents, rendered in-app from `frontend/src/policies.generated.ts`).
- Browser test: `frontend/e2e/policies.spec.ts` (pre-login and authenticated navigation, table rendering, mobile reflow, Axe).
- Competitive analysis: `docs/business/COMPETITIVE_ANALYSIS.md`.
- Business readiness: `docs/business/BUSINESS_READINESS.md`.
- Model/dataset license metadata verified via Hugging Face API on 2026-12-21.

## Onboarding and production-image browser smoke
- Onboarding browser test: `frontend/e2e/bootstrap.spec.ts` (Chromium + Firefox, isolated fresh schema per browser).
- Results: `docs/evidence/browser-bootstrap-results.json` (2 passed).
- Production Docker image browser smoke: `frontend/scripts/docker_browser_smoke.mjs`; result `docs/evidence/docker-browser-smoke.json`; screenshots `docs/evidence/docker-browser-*.png` (fictional data only).
- Production-mode HTTPS browser smoke: `docs/evidence/production-https-smoke.json` (self-signed local TLS; headers, Secure/HttpOnly/SameSite cookie, persistence).
- Backup/restore drill: `docs/evidence/backup-restore.json` (re-run 2026-12-21 against current schema).
