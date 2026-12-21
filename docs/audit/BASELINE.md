# Baseline — 2026-12-21

## Repository baseline
- Repository: `/home/watcher/Desktop/TheCommander`
- Active branch at baseline: `main`
- Baseline commit: `66dad75e2d1d258945b6f6754cc14d4bd79ddddf` (`fix: harden run lifecycle races and schedule backoff, add browser voice UX`)
- Working tree: clean before changes.
- Remotes: `origin https://github.com/RafalW3bCraft/TheCommander.git`
- Remote branches inspected: `origin/main` (`66dad75`), `origin/vultr` (`50f7c0c`, contained in main), `origin/feat/enhance-codex-+` (`9cf3f2d`, contained in main), `origin/rebuild/personal-ai` (`25de359`, historical).
- Recovery branch: `audit/thecommander-baseline` at `66dad75`.
- Additive work branches created from the baseline: `engineering/product-stabilization`, `feature/patram-document-intelligence`, `feature/visionpsy-visual-operator`, `integration/thecommander-next`, `release/production`.

## Baseline verification
Environment: Python 3.13.5, Node 22.24.0, Docker 26.1.5, isolated PostgreSQL 17 container on `127.0.0.1:55432`.

- Ruff, Ruff format, mypy: passed.
- Backend: **217 passed, 6 skipped**, **88.45% coverage** (`/tmp/baseline-verify.txt`).
- OpenAPI/TypeScript generation: passed.
- Frontend format, lint, TypeScript and Vite production build: passed.
- Playwright initial attempt failed because Chromium 1248 was not installed; after installing the matching browser, **7 passed, 5 failed**.
- The five real browser failures were stale connection-status assertions (`validated`/`revoked` vs `Ready`/`Removed`) and Axe `label-content-name-mismatch` on voice controls.
- `npm audit` reported 10 vulnerabilities (8 moderate, 2 critical: `cross-spawn` and `vite`).

## Baseline branch findings
- The previous lifecycle hardening commit is real and present: lease-safe `Engine.finish`, conditional `runs.cancel`, safe `Worker.recover`, schedule budget backoff and queued-event insertion.
- The specialist audit still found P1 gaps: owner-lock wait timeout, post-injection context overflow, one bad schedule aborting all dispatch, cancellation masking executing writes, mixed-case GitHub confirmation, project deletion FK conflicts, and migration statement timeout.
