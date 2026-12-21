# Integration Test Report

- Isolated PostgreSQL 17 container on `127.0.0.1:55432`.
- Baseline backend: **217 passed, 6 skipped, 88.45% coverage**.
- Added tests: `tests/test_hardening.py`, `tests/test_document_intelligence.py`, `tests/test_document_evaluation.py`, gated `tests/test_document_patram_live.py`.
- Document Intelligence tests cover: normalization, arithmetic, ACCEPT/REVIEW/ABSTAIN policy, Patram HTTP vLLM/Transformers contracts, production test-double refusal, upload validation, worker processing, human review, export, owner isolation, PDF rendering/page limits, lease recovery, cancellation and evaluation metrics.
- ## Final local backend run

- **241 passed, 7 skipped, 86.50% coverage** in 642.89 seconds.
- Skips are gated real Docker/gVisor sandbox tests and the gated real Patram GPU test.
- Ruff, formatting, mypy and secret scan passed.
- **GitHub Actions `verify` passed** on `integration/thecommander-next` (run 50762651318) and `feature/patram-document-intelligence` (run 50762660253).
- Evidence: `docs/evidence/test-results.json`.
