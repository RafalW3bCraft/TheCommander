# Codex Continuation

## Historical build context
- Repository: `/home/watcher/Desktop/TheCommander`
- Working branch: `integration/thecommander-next` (latest; verified code commit `6f21b1f`; GitHub Actions `verify` passed, run `50790915402`)
- Baseline preserved: `main` and `audit/thecommander-baseline` at `66dad75`; `release/production` untouched
- Base stabilization commit: `18206d6` on `engineering/product-stabilization`
- Product stabilization: completed and locally verified
- Policies, attribution and business analysis: implemented and browser verified
- VisionPsy: deferred until 11–17 January 2027 (no competition code written)
- Release decision: **LOCAL VERIFICATION COMPLETE — not production-ready**

## Completed phases
1. Repository/branch/tool discovery and baseline preservation.
2. Baseline verification and P1/P2 stabilization fixes with regression tests.
3. Render blueprint, dynamic port, PostgreSQL notes, health endpoints and deployment documentation.
4. VisionPsy documentation and submission packages.
5. In-app Policies workspace (pre-login and authenticated), 13 policy drafts, visible RafalW3bCraft copyright/builder attribution, competitive analysis and business readiness assessment.
6. Hourly verification cron installed with committed `scripts/hourly_verification.sh`.

## Historical results (2026-12-21)
- Backend: **243 passed, 7 skipped, 87.07% coverage** (599.44 s).
- Browser: **Chromium 14/14 passed**; **Firefox 14/14 passed**; **first-time onboarding 2/2** (Chromium + Firefox, isolated fresh schema per browser); Policies page checked at 320–1920 px widths.
- Production Docker image browser smoke: policies, bootstrap, memory reload/re-login persistence passed with 0 page/server errors (`docs/evidence/docker-browser-smoke.json`).
- Backup/restore drill: passed against current schema (memory, settings, encrypted connection, migrations, notes archive).
- Production-mode HTTPS browser smoke: HSTS, CSP, nosniff, no-referrer, no-store, Secure/HttpOnly/SameSite=Strict cookie and HTTPS persistence passed (`docs/evidence/production-https-smoke.json`).
- WebKit: blocked by missing host libraries `libicu74` and `libjpeg-turbo8`.
- Ruff, Ruff format, mypy (57 files), secret scan: passed.
- Frontend format, lint, production build: passed.
- `npm audit`: 0 vulnerabilities. `pip-audit` main + memory service: no known vulnerabilities (local CPU Torch skipped, not on PyPI).
- Docker production-image smoke: passed (see `docs/evidence/docker-smoke.txt`); includes browser-driven verification.
- Packaged-release clean Compose smoke: blocked on this host (Docker Compose plugin missing); manifest/archive inputs verified and production image built/run directly.
- GitHub Actions `verify`: runs `50790915402` (integration) and `50790920763` (feature) passed at `6f21b1f` (includes onboarding browser suite).

## Hourly verification
- Cron entry (user crontab): `0 * * * * /home/watcher/Desktop/TheCommander/scripts/hourly_verification.sh >> /home/watcher/Desktop/TheCommander/.runtime/hourly/cron.log 2>&1`
- Output JSON: `.runtime/hourly/<UTC timestamp>.json`; failures also appended to `.runtime/hourly/cron.log`.
- Checks: git status, Ruff, Ruff format, mypy, frontend format/lint/build, latest GitHub Actions status for `integration/thecommander-next`.
- Set `FULL_VERIFY=1` to also run `./scripts/verify.sh` (includes the 10-minute backend suite and browser tests).

## Remaining blockers
- Render deployment: blocked by no Render credentials/authorization; paid plans require owner approval.
- `netzah.tech` DNS cutover: blocked by no DNS/Render authorization; existing Zoho MX/SPF/verification records must be preserved.
- Live Nebius/Tavily/GitHub verification: current provider credentials absent.
- Production browser acceptance: not run.
- Legal review of `docs/policies/` and operator identity/contact: pending owner action.
- VisionPsy implementation: blocked by official 11–17 January 2027 window.

## Test commands
```sh
# Isolated PostgreSQL 17 (Docker)
docker run -d --name tc-test-pg -e POSTGRES_USER=watcher \
  -e POSTGRES_PASSWORD=fictional-test-password -e POSTGRES_DB=postgres \
  -p 127.0.0.1:55432:5432 postgres:17-alpine

export TEST_DATABASE_URL=postgresql://watcher:fictional-test-password@127.0.0.1:55432/postgres
export PATH="/home/watcher/.hermes/tools/uv-0.13.5-linux-x64:$PATH"
uv sync --frozen
uv run ruff check main.py commander memory_service tests scripts
uv run ruff format --check main.py commander memory_service tests scripts
uv run mypy commander
uv run pytest --cov=commander --cov-report=term-missing
npm --prefix frontend ci
npm --prefix frontend run format:check
npm --prefix frontend run lint
npm --prefix frontend run build
npm --prefix frontend run test:e2e
npm --prefix frontend run test:e2e:bootstrap
PW_BOOTSTRAP_FIREFOX=1 npm --prefix frontend run test:e2e:bootstrap   # Chromium + Firefox
npm --prefix frontend run test:e2e:cross-browser -- --project=firefox
npm --prefix frontend run policies:generate   # after editing docs/policies/*.md
# Production-image browser smoke (after starting Docker API):
# BASE_URL=http://127.0.0.1:18001 BOOTSTRAP_TOKEN=... node frontend/scripts/docker_browser_smoke.mjs
```

## Environment requirements
- Python 3.13, Node 22.12+, PostgreSQL 17, Chromium 1248 + Firefox for Playwright 1.64.1.
- For Render: owner authorization, paid plans, secrets and DNS access.

## Competition deadlines
- VisionPsy: opens **11 January 2027 12:00 UTC**, deadline **17 January 2027 16:00 UTC**.

## Next exact action
1. Confirm the GitHub Actions verification workflow passes on main.
2. With owner authorization and approved plans: deploy `render.yaml`, configure `netzah.tech` using Render-generated DNS values while preserving Zoho records, and execute `docs/testing/PRODUCTION_ACCEPTANCE.md`.
3. Obtain legal review of `docs/policies/`, publish operator identity/contact, and complete `docs/business/BUSINESS_READINESS.md` open blockers.
4. On 11 January 2027: implement VisionPsy Track 2 on `feature/visionpsy-visual-operator` and run the five-case evaluator.
