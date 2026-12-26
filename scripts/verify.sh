#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
uv sync --frozen
uv run python -c 'from scripts.test_database import require_test_database_url; require_test_database_url()'
uv run ruff check main.py commander memory_service tests scripts
uv run ruff format --check main.py commander memory_service tests scripts
uv run mypy commander
uv run pytest --cov=commander --cov-report=term-missing
uv run python -m scripts.export_openapi
npm --prefix frontend ci
npm --prefix frontend run api:types
npm --prefix frontend run format:check
npm --prefix frontend run lint
npm --prefix frontend run build
npm --prefix frontend run test:e2e
npm --prefix frontend run test:e2e:bootstrap
# Report every independent security check, then fail the release if any failed.
# A failed memory setup must never fall back to scanning an unrelated environment.
audit_memory() {
  local packages
  uv sync --project memory_service --frozen || return 1
  packages="$(memory_service/.venv/bin/python -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')" || return 1
  [[ -n "$packages" ]] || return 1
  uv run pip-audit --path "$packages" --skip-editable --timeout 60
}

failed=()
run_check() {
  local label="$1"
  shift
  printf '\nChecking %s\n' "$label"
  if "$@"; then
    printf 'Passed %s\n' "$label"
  else
    failed+=("$label")
    printf 'Failed %s\n' "$label" >&2
  fi
}

run_check application-dependencies uv run pip-audit --local --skip-editable --timeout 60
run_check memory-dependencies audit_memory
run_check frontend-dependencies npm --prefix frontend audit --audit-level=high
run_check configured-secrets uv run python scripts/scan_secrets.py
if (( ${#failed[@]} )); then
  printf 'Release blocked by %s\n' "${failed[*]}" >&2
  exit 1
fi
