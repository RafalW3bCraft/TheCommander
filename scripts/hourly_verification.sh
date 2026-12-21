#!/usr/bin/env bash
# Hourly, bounded verification for TheCommander. Writes only under .runtime/hourly.
set -uo pipefail
cd "$(dirname "$0")/.."
mkdir -p .runtime/hourly
stamp="$(date -u +%Y%m%dT%H%M%SZ)"
out=".runtime/hourly/${stamp}.json"
uv_bin="${UV_BIN:-/home/watcher/.hermes/tools/uv-0.13.5-linux-x64/uv}"
status=ok
checks=()

run_check() {
  local name="$1"; shift
  if "$@" >/tmp/tc-hourly-command.log 2>&1; then
    checks+=("${name}:pass")
  else
    status=degraded
    checks+=("${name}:fail")
    printf '%s\n' "--- ${name} failure ---" >> .runtime/hourly/cron.log
    tail -40 /tmp/tc-hourly-command.log >> .runtime/hourly/cron.log
  fi
}

run_check "git_status" git status --porcelain
run_check "ruff" .venv/bin/ruff check commander tests scripts main.py memory_service patram_runtime
run_check "ruff_format" .venv/bin/ruff format --check commander tests scripts main.py memory_service patram_runtime
run_check "mypy" .venv/bin/mypy commander
run_check "frontend_format" npm --prefix frontend run format:check
run_check "frontend_lint" npm --prefix frontend run lint
run_check "frontend_build" npm --prefix frontend run build

ci_status="unavailable"
if command -v gh >/dev/null 2>&1; then
  if gh run list --repo RafalW3bCraft/TheCommander --branch integration/thecommander-next --limit 1 --json databaseId,status,conclusion,url >/tmp/tc-hourly-ci.json 2>/dev/null; then
    ci_status="$(cat /tmp/tc-hourly-ci.json)"
  fi
fi

if [ "${FULL_VERIFY:-0}" = "1" ]; then
  run_check "full_verify" ./scripts/verify.sh
fi

python3 - "$out" "$status" "$stamp" "${checks[@]}" "$ci_status" <<'PY'
import json, subprocess, sys
out, status, stamp, *rest = sys.argv[1:]
ci = rest.pop() if rest else "unavailable"
checks = rest
head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
branch = subprocess.check_output(["git", "rev-parse", "--abbrev-ref", "HEAD"], text=True).strip()
dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], text=True).strip())
try:
    ci_value = json.loads(ci)
except Exception:
    ci_value = ci
with open(out, "w") as f:
    json.dump({
        "timestamp": stamp,
        "branch": branch,
        "commit": head,
        "dirty": dirty,
        "status": status,
        "checks": checks,
        "github_actions": ci_value,
    }, f, indent=2)
    f.write("\n")
PY
printf '%s %s %s\n' "$stamp" "$status" "$out"
