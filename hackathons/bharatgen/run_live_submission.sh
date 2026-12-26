#!/usr/bin/env bash
# Build an isolated evidence folder. Never alter the published report or send a submission.
set -euo pipefail
cd "$(dirname "$0")/../.."
case "${PATRAM_ADAPTER:-}" in
  transformers|vllm) ;;
  *) echo "Set PATRAM_ADAPTER to transformers or vllm for a real Patram run." >&2; exit 2 ;;
esac
: "${PATRAM_BASE_URL:?Configure a private Patram endpoint}"
: "${PATRAM_MODEL_REVISION:?Pin the 40-character model revision}"
: "${CORD_ROOT:?Supply the pinned CORD test export}"
if [[ "$PATRAM_MODEL_REVISION" != 02bef1fe7f87ee19288aacca852a7314567e3d96 ]]; then
  echo "Expected the Patram 1.5 revision in MODEL_SETUP.md" >&2
  exit 2
fi
if [[ "$PATRAM_ADAPTER" == transformers ]]; then
  : "${PATRAM_API_KEY:?The private runtime requires a bearer key}"
fi
export PATRAM_MODEL=bharatgenai/Patram1.5-7B MODEL=bharatgenai/Patram1.5-7B
export PATRAM_LIVE_MODE="patram_$PATRAM_ADAPTER"
unset RESULTS_PATH LIMIT SPLIT INPUT_DIR LABELS
# Pin the checkout before the first model request and check again before combining reports.
check_checkout() {
  local current changes
  current="$(git rev-parse --verify HEAD 2>/dev/null)" || {
    echo "A Git checkout is required for submission evidence." >&2
    return 2
  }
  changes="$(git status --porcelain --untracked-files=no)" || return 2
  if [[ -n "$changes" || "$current" != "${1:-$current}" ]]; then
    echo "Tracked files or revision changed. Use a clean checkout for submission evidence." >&2
    return 2
  fi
  printf '%s' "$current"
}
commit="$(check_checkout)"
uv sync --frozen
.venv/bin/python - <<'PY'
import json
import os
from pathlib import Path
from commander.document_intelligence.evaluate import load_cord_cases, validate_live_settings, verify_cord_cases
from scripts.export_cord_test import DATASET, REVISION

validate_live_settings(
    os.environ["PATRAM_BASE_URL"], os.environ["PATRAM_MODEL_REVISION"],
    os.environ["PATRAM_ADAPTER"], os.environ.get("PATRAM_API_KEY", ""),
)
root = Path(os.environ["CORD_ROOT"])
source = json.loads((root / "source.json").read_text())
if (source["dataset"], source["revision"], source["split"]) != (DATASET, REVISION, "test"):
    raise SystemExit("Unexpected CORD provenance")
if len(json.loads((root / "test.json").read_text())) != 100:
    raise SystemExit("Incomplete CORD export")
cases = load_cord_cases(root)
if len(cases) != 95:
    raise SystemExit("Expected exactly 95 labelled totals from the pinned CORD export")
print(f"Eligible CORD receipts: {len(cases)}/100, fingerprint {verify_cord_cases(cases)}")
PY
RUN_PATRAM_GPU=1 .venv/bin/python -m pytest -q tests/test_document_patram_live.py
mkdir -p .runtime
out="$(mktemp -d .runtime/patram-XXXXXXXX)"
for suite in synthetic cord; do
  check_checkout "$commit" >/dev/null
  options=()
  if [[ "$suite" == cord ]]; then options+=(--verify-cord); fi
  SUITE="$suite" OUT="$out/$suite" ./hackathons/bharatgen/run_evaluation.sh "${options[@]}"
done
check_checkout "$commit" >/dev/null
{
  printf '# Patram 1.5 live evaluation\n\n## Synthetic Indian bills\n\n'
  cat "$out/synthetic/report.md"
  printf '\n## CORD v2 test split\n\n'
  printf 'Source: NAVER CLOVA, CORD v2 (CC BY 4.0). Review the eligible count against 100 exported receipts.\n\n'
  cat "$out/cord/report.md"
} > "$out/RESULTS.md"
printf 'Review the measured report and both failures.jsonl files in %s before publication.\n' "$out"
