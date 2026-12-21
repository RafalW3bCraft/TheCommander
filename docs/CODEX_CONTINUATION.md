# Codex Continuation

## Current state
- Repository: `/home/watcher/Desktop/TheCommander`
- Working branch: `integration/thecommander-next` (verified tip `ba89936`; GitHub Actions `verify` passed)
- Base stabilization commit: `18206d6` on `engineering/product-stabilization`
- BharatGen feature commits: `6df7146` + evidence `d9f5794` on `feature/patram-document-intelligence`; fast-forwarded to `integration/thecommander-next`
- Baseline commit: `66dad75` on `main` and `audit/thecommander-baseline`
- Product stabilization: completed and locally verified.
- BharatGen Document Intelligence: implemented on the feature branch; real GPU inference remains blocked.
- VisionPsy: deferred until 11–17 January 2027.

## Completed phases
1. Repository/branch/tool discovery and baseline preservation.
2. Baseline verification (backend 217 passed/6 skipped, 88.45%; frontend build/lint; Playwright failures identified).
3. P1/P2 stabilization fixes and regression tests.
4. BharatGen Document Intelligence backend, worker, adapters, verification, policy, evaluation, UI and browser tests.
5. Render blueprint, dynamic port, PostgreSQL notes, health endpoints and deployment documentation.
6. BharatGen/VisionPsy documentation and submission packages.

## Remaining phases / blockers
- Real Patram 1.5 GPU inference and synthetic/CORD evaluation: blocked by no authorized GPU/Hugging Face access.
- Render deployment: blocked by no Render credentials/authorization; paid plans require owner approval.
- `netzah.tech` DNS cutover: blocked by no DNS/Render authorization; existing MX/SPF/Zoho records must be preserved.
- VisionPsy implementation: blocked by official 11–17 January 2027 window.
- Live Nebius/Tavily/GitHub verification: current provider credentials absent.
- Production browser acceptance: not run.

## Test commands
```sh
# Isolated PostgreSQL 17 (Docker)
docker run -d --name tc-test-pg -e POSTGRES_USER=watcher \
  -e POSTGRES_PASSWORD=fictional-test-password -e POSTGRES_DB=postgres \
  -p 127.0.0.1:55432:5432 postgres:17-alpine

export TEST_DATABASE_URL=postgresql://watcher:fictional-test-password@127.0.0.1:55432/postgres
uv sync --frozen
uv run ruff check commander tests scripts main.py memory_service
uv run ruff format --check commander tests scripts main.py memory_service
uv run mypy commander
uv run pytest --cov=commander --cov-report=term-missing
npm --prefix frontend ci
npm --prefix frontend run format:check
npm --prefix frontend run lint
npm --prefix frontend run build
npm --prefix frontend run test:e2e
```

## Environment requirements
- Python 3.13, Node 22.12+, PostgreSQL 17, Chromium 1248 for Playwright 1.64.1.
- For live Patram: NVIDIA GPU with ~20 GB+ VRAM, accepted Hugging Face access to `bharatgenai/Patram1.5-7B`, pinned `PATRAM_MODEL_REVISION`.
- For Render: owner authorization, paid plans, secrets and DNS access.

## Competition deadlines
- BharatGen Patram Innovision: **28 December 2026, 11:59 PM IST**.
- VisionPsy: opens **11 January 2027 12:00 UTC**, deadline **17 January 2027 16:00 UTC**.

## Next exact action
Run the final full backend/Playwright verification on the committed feature branch, then, if authorized:
1. Start `patram_runtime` on the GPU host and run `RUN_PATRAM_GPU=1 uv run pytest tests/test_document_patram_live.py`.
2. Run the live synthetic evaluation and CORD export evaluation.
3. Deploy `render.yaml` with approved plans, configure `netzah.tech` using Render-generated DNS values, and run `docs/testing/PRODUCTION_ACCEPTANCE.md`.
4. On 11 January 2027, implement VisionPsy Track 2 on `feature/visionpsy-visual-operator` and run the five-case evaluator.
