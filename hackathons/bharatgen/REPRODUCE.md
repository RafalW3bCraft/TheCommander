# Reproduce

The official Track 3 rules ask for one script that runs the evaluation and prints results, and judges test on documents of their own. Use `run_evaluation.sh`; it writes full evidence and prints the report.

## One-command evaluation

Before any Transformers example, inject PATRAM_API_KEY into the environment through a secret store. The private runtime must return both the model and its matching revision. Replace each revision placeholder with the exact SHA from MODEL_SETUP.md.

```sh
# Offline harness check (test double — NOT Patram accuracy)
./hackathons/bharatgen/run_evaluation.sh

# Live Patram 1.5 via the private GPU runtime (Transformers adapter)
PATRAM_ADAPTER=transformers \
PATRAM_BASE_URL=http://127.0.0.1:8009 \
PATRAM_MODEL_REVISION=02bef1fe7f87ee19288aacca852a7314567e3d96 \
./hackathons/bharatgen/run_evaluation.sh

# Live Patram 1.5 via an authorized vLLM server
PATRAM_ADAPTER=vllm \
PATRAM_BASE_URL=http://127.0.0.1:8000/v1 \
PATRAM_MODEL_REVISION=02bef1fe7f87ee19288aacca852a7314567e3d96 \
./hackathons/bharatgen/run_evaluation.sh
```

## Judge-supplied documents (independent testing)

Put PNG/JPEG/PDF bills in a directory. Labels are optional; without labels accuracy is reported as `null` while ACCEPT/REVIEW/ABSTAIN routing counts are still printed.

```sh
# No labels: routing and raw predictions only
SUITE=directory INPUT_DIR=/path/to/documents \
PATRAM_ADAPTER=transformers PATRAM_BASE_URL=http://127.0.0.1:8009 \
PATRAM_MODEL_REVISION=02bef1fe7f87ee19288aacca852a7314567e3d96 ./hackathons/bharatgen/run_evaluation.sh

# With labels: JSON object keyed by filename or stem
# { "bill-001.png": {"amount": "1298.00", "currency": "INR"}, "missing-002.png": null }
SUITE=directory INPUT_DIR=/path/to/documents LABELS=/path/to/labels.json \
PATRAM_ADAPTER=transformers PATRAM_BASE_URL=http://127.0.0.1:8009 \
PATRAM_MODEL_REVISION=02bef1fe7f87ee19288aacca852a7314567e3d96 ./hackathons/bharatgen/run_evaluation.sh
```

- `null` means the document is expected to have no usable final total (missing/unreadable), so ABSTAIN counts as correct detection.
- Ground truth is read only by the harness; it is never sent to the model.
- File names are not passed to the model; outputs include the source filename only for reviewer traceability.

Use an explicit `null` for a known missing total. Omit the document key when the answer is unknown. Each label object must include `amount`. Use a three-letter currency code consistent with the printed amount. The loader rejects malformed labels before sending documents to the model.

## Reading the report

Read held-out Indian results separately from development and CORD. The Markdown table gives rates and underlying counts for each split. N/A means the denominator was zero. Use `metrics.json` for the complete aggregate and per-category breakdown. The counts of requests for each method describe the cost of running that method alone. The evaluation reuses the full-page and cropped reads.

Use the second table to compare C with A and B on the same labelled bills. For each baseline, its wrong accepts equal `wrong_held + wrong_corrected + wrong_retained`. C’s wrong accepts equal `wrong_retained + new_wrong`. A held bill went to review or abstention. Read `correct_held` alongside errors caught to see how often C held back a previously correct answer. These counts are in `metrics.json` under `paired_comparisons`. The table excludes unlabelled bills. Duplicate, missing or inconsistent method records stop report generation.

For a held-out rehearsal, run `SUITE=all SPLIT=heldout ./hackathons/bharatgen/run_evaluation.sh`. This selects only the 30 held-out bills and requires no CORD export. With the default scripted adapter these numbers check the harness only. CORD and directory suites use the test split.

## CORD v2 public benchmark

Export the CORD v2 test split to `test.json` (image paths + `ground_truth`/`gt_parse` with `total.total_price`) and run:

```sh
SUITE=cord CORD_ROOT=/path/to/cord-export \
PATRAM_ADAPTER=transformers PATRAM_BASE_URL=http://127.0.0.1:8009 \
PATRAM_MODEL_REVISION=02bef1fe7f87ee19288aacca852a7314567e3d96 ./hackathons/bharatgen/run_evaluation.sh
```

CORD v2 is CC-BY-4.0 and is not redistributed here. Report Indonesian receipt results separately from the Indian stress suite.

## Outputs

Every run writes `config.json`, `environment.json`, `predictions.jsonl`, `normalized.jsonl`, `failures.jsonl`, `metrics.json`, `report.md` and `manifest.json`, and prints the report to stdout. A live run can also update `RESULTS.md` with `RESULTS_PATH=hackathons/bharatgen/RESULTS.md`.

## Requirements for live inference

1. Authorized NVIDIA GPU with roughly 20 GB+ VRAM and accepted Hugging Face access to `bharatgenai/Patram1.5-7B`.
2. Start `patram_runtime/server.py` on the GPU host (see `MODEL_SETUP.md`) or use an authorized vLLM endpoint.
3. Pin `PATRAM_MODEL_REVISION` to the exact commit SHA. Never use `DOCUMENT_ADAPTER=test_double` in production.

## Full Track 3 evidence run

Use a clean Git checkout at the exact revision under evaluation. Run from the repository root with Python 3.13 and uv. The live submission script checks HEAD and tracked files before the smoke test, before each benchmark and before combining reports. A ZIP or modified checkout can still run the general evaluation script. Export the public test split once to an unused private directory. Keep the images out of the repository.

```sh
uv run --frozen --with 'datasets>=4,<5' --with socksio python scripts/export_cord_test.py .runtime/cord-test
export CORD_ROOT="$PWD/.runtime/cord-test"
export PATRAM_ADAPTER=transformers
export PATRAM_MODEL_REVISION=02bef1fe7f87ee19288aacca852a7314567e3d96
# Inject PATRAM_BASE_URL and PATRAM_API_KEY through the private runtime's secret store.
./hackathons/bharatgen/run_live_submission.sh
```

The script checks the exact model revision, dataset revision, export count and the fingerprint of the 95 eligible receipts before the first model call. It checks the in-memory CORD inputs again just before scoring them. A mismatch stops the run. Compare the export against [the input audit](DATASET.md#input-audit-on-26-december-2026) before proceeding. It prints separate reports and saves each run in a new private directory. It will not use the scripted adapter. For a compatible private vLLM endpoint, set PATRAM_ADAPTER=vllm and include /v1 in the URL. Confirm its served revision separately.

On 26 December the pinned export contained 95 labelled totals out of 100 test receipts. The other five lack total.total_price. The evaluation excludes these rows because a missing annotation does not establish whether a total was printed. The full comparison uses 310 model requests for the 155 eligible documents, plus the smoke test. Baseline A accounts for one read per case. B always uses a second read. C uses that crop only when the full-page result contains a total and the model has not abstained. Otherwise C counts only the first read and its latency. The report includes development, held-out and public test counts. Do not present a pooled score as an Indian field estimate.

Inspect both failure logs, verify results against source images, and only then publish the measured tables and a redacted case analysis. Keep raw images and sensitive records private.
