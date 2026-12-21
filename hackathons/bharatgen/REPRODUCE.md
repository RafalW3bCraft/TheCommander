# Reproduce

The official Track 3 rules ask for one script that runs the evaluation and prints results, and judges test on documents of their own. Use `run_evaluation.sh`; it writes full evidence and prints the report.

## One-command evaluation

```sh
# Offline harness check (test double — NOT Patram accuracy)
./hackathons/bharatgen/run_evaluation.sh

# Live Patram 1.5 via the private GPU runtime (Transformers adapter)
PATRAM_ADAPTER=transformers \
PATRAM_BASE_URL=http://127.0.0.1:8009 \
PATRAM_MODEL_REVISION=<pinned-sha> \
./hackathons/bharatgen/run_evaluation.sh

# Live Patram 1.5 via an authorized vLLM server
PATRAM_ADAPTER=vllm \
PATRAM_BASE_URL=http://127.0.0.1:8000/v1 \
PATRAM_MODEL_REVISION=<pinned-sha> \
./hackathons/bharatgen/run_evaluation.sh
```

## Judge-supplied documents (independent testing)

Put PNG/JPEG/PDF bills in a directory. Labels are optional; without labels accuracy is reported as `null` while ACCEPT/REVIEW/ABSTAIN routing counts are still printed.

```sh
# No labels: routing and raw predictions only
SUITE=directory INPUT_DIR=/path/to/documents \
PATRAM_ADAPTER=transformers PATRAM_BASE_URL=http://127.0.0.1:8009 \
PATRAM_MODEL_REVISION=<pinned-sha> ./hackathons/bharatgen/run_evaluation.sh

# With labels: JSON object keyed by filename or stem
# { "bill-001.png": {"amount": "1298.00", "currency": "INR"}, "missing-002.png": null }
SUITE=directory INPUT_DIR=/path/to/documents LABELS=/path/to/labels.json \
PATRAM_ADAPTER=transformers PATRAM_BASE_URL=http://127.0.0.1:8009 \
PATRAM_MODEL_REVISION=<pinned-sha> ./hackathons/bharatgen/run_evaluation.sh
```

- `null` means the document is expected to have no usable final total (missing/unreadable), so ABSTAIN counts as correct detection.
- Ground truth is read only by the harness; it is never sent to the model.
- File names are not passed to the model; outputs include the source filename only for reviewer traceability.

## CORD v2 public benchmark

Export the CORD v2 test split to `test.json` (image paths + `ground_truth`/`gt_parse` with `total.total_price`) and run:

```sh
SUITE=cord CORD_ROOT=/path/to/cord-export \
PATRAM_ADAPTER=transformers PATRAM_BASE_URL=http://127.0.0.1:8009 \
PATRAM_MODEL_REVISION=<pinned-sha> ./hackathons/bharatgen/run_evaluation.sh
```

CORD v2 is CC-BY-4.0 and is not redistributed here. Report Indonesian receipt results separately from the Indian stress suite.

## Outputs

Every run writes `config.json`, `environment.json`, `predictions.jsonl`, `normalized.jsonl`, `failures.jsonl`, `metrics.json`, `report.md` and `manifest.json`, and prints the report to stdout. A live run can also update `RESULTS.md` with `RESULTS_PATH=hackathons/bharatgen/RESULTS.md`.

## Requirements for live inference

1. Authorized NVIDIA GPU with roughly 20 GB+ VRAM and accepted Hugging Face access to `bharatgenai/Patram1.5-7B`.
2. Start `patram_runtime/server.py` on the GPU host (see `MODEL_SETUP.md`) or use an authorized vLLM endpoint.
3. Pin `PATRAM_MODEL_REVISION` to the exact commit SHA. Never use `DOCUMENT_ADAPTER=test_double` in production.
