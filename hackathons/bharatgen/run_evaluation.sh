#!/usr/bin/env bash
# One-command BharatGen Track 3 evaluation. Prints the report to stdout.
# Live Patram example:
#   PATRAM_ADAPTER=transformers PATRAM_BASE_URL=http://127.0.0.1:8009 \
#   PATRAM_MODEL_REVISION=<sha> ./hackathons/bharatgen/run_evaluation.sh
# Judge-supplied documents:
#   SUITE=directory INPUT_DIR=/path/to/docs LABELS=/path/to/labels.json \
#   PATRAM_ADAPTER=transformers ... ./hackathons/bharatgen/run_evaluation.sh
set -euo pipefail
cd "$(dirname "$0")/../.."

SUITE="${SUITE:-synthetic}"
ADAPTER="${PATRAM_ADAPTER:-test-double}"
OUT="${OUT:-hackathons/bharatgen/evaluation/run-$(date -u +%Y%m%dT%H%M%SZ)}"

if [ -x .venv/bin/python ]; then
  PY=(.venv/bin/python)
else
  PY=(uv run python)
fi

args=(--suite "$SUITE" --adapter "$ADAPTER" --out "$OUT")
[ -n "${SPLIT:-}" ] && args+=(--split "$SPLIT")
[ -n "${LIMIT:-}" ] && args+=(--limit "$LIMIT")
[ -n "${MODEL:-}" ] && args+=(--model "$MODEL")
[ -n "${CORD_ROOT:-}" ] && args+=(--cord-root "$CORD_ROOT")
[ -n "${INPUT_DIR:-}" ] && args+=(--input-dir "$INPUT_DIR")
[ -n "${LABELS:-}" ] && args+=(--labels "$LABELS")
[ -n "${PATRAM_BASE_URL:-}" ] && args+=(--patram-base-url "$PATRAM_BASE_URL")
# The adapter reads PATRAM_API_KEY directly from the environment.
[ -n "${PATRAM_MODEL_REVISION:-}" ] && args+=(--model-revision "$PATRAM_MODEL_REVISION")
[ -n "${RESULTS_PATH:-}" ] && args+=(--results-path "$RESULTS_PATH")

if [ "$ADAPTER" != "test-double" ]; then
  if [ -z "${PATRAM_BASE_URL:-}" ] || [ -z "${PATRAM_MODEL_REVISION:-}" ]; then
    echo "Live evaluation requires PATRAM_BASE_URL and PATRAM_MODEL_REVISION." >&2
    exit 2
  fi
else
  echo "TEST DOUBLE: harness verification only. These numbers are NOT Patram accuracy." >&2
fi
if [ "$SUITE" = "directory" ] && [ -z "${INPUT_DIR:-}" ]; then
  echo "SUITE=directory requires INPUT_DIR." >&2
  exit 2
fi
if [[ "$SUITE" == cord || ( "$SUITE" == all && "${SPLIT:-all}" != dev && "${SPLIT:-all}" != heldout ) ]]; then
  if [ -z "${CORD_ROOT:-}" ]; then
    echo "SUITE=$SUITE requires CORD_ROOT (exported CORD v2 test split)." >&2
    exit 2
  fi
fi

"${PY[@]}" -m commander.document_intelligence.evaluate "${args[@]}" "$@"
