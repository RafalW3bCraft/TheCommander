# Reproduce

## Offline harness check (test double — not Patram accuracy)
```sh
uv run python -m commander.document_intelligence.evaluate \
  --suite synthetic --adapter test-double \
  --out hackathons/bharatgen/evaluation/fixture-run
```

## Live Patram evaluation (authorized GPU required)
1. Start `patram_runtime/server.py` on the GPU host with `PATRAM_MODEL_REVISION` pinned.
2. Run:
```sh
uv run python -m commander.document_intelligence.evaluate \
  --suite synthetic --adapter transformers \
  --patram-base-url http://127.0.0.1:8009 \
  --model-revision "$PATRAM_MODEL_REVISION" \
  --out hackathons/bharatgen/evaluation/live-run \
  --results-path hackathons/bharatgen/RESULTS.md
```
3. For vLLM use `--adapter vllm` and the vLLM `/v1` base URL.
4. For CORD v2 export the test split to `test.json` and add `--suite all --cord-root <path>`.

Each run writes `config.json`, `environment.json`, `predictions.jsonl`, `normalized.jsonl`, `failures.jsonl`, `metrics.json`, `report.md` and `manifest.json`.
