# Integration Test Report

- Isolated PostgreSQL 17 container on `127.0.0.1:55432`.
- Baseline backend: **217 passed, 6 skipped, 88.45% coverage**.
- Hardening tests: `tests/test_hardening.py`.

## Historical local backend run

- **241 passed, 7 skipped, 86.50% coverage** in 642.89 seconds.
- Skips included gated real Docker/gVisor sandbox tests.
- Ruff, formatting, mypy and secret scan passed.
- Evidence: `docs/evidence/test-results.json`.
