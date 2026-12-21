#!/usr/bin/env bash
# Seven-round hourly audit/build/browser/verify loop for TheCommander.
# Each round writes .runtime/rounds/round-N.json and round-N.log.
set -uo pipefail
cd "$(dirname "$0")/.." 2>/dev/null || cd "$(dirname "$0")/.."

TOTAL="${ROUND_TOTAL:-7}"
STATE_DIR=".runtime/rounds"
mkdir -p "$STATE_DIR"
count_file="$STATE_DIR/count"
round=$(( $(cat "$count_file" 2>/dev/null || echo 0) + 1 ))
if [ "$round" -gt "$TOTAL" ]; then
  echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) all $TOTAL rounds complete; no-op"
  exit 0
fi
echo "$round" > "$count_file"

stamp="$(date -u +%Y%m%dT%H%M%SZ)"
log="$STATE_DIR/round-${round}.log"
out="$STATE_DIR/round-${round}.json"
export TEST_DATABASE_URL="${TEST_DATABASE_URL:-postgresql://watcher:fictional-test-password@127.0.0.1:55432/postgres}"
export PATH="/home/watcher/.hermes/tools/uv-0.13.5-linux-x64:$PATH"

checks=()
status="ok"
start_all=$(date +%s)

run_step() {
  local name="$1"; shift
  local started ended rc
  started=$(date +%s)
  {
    echo "===== [round $round] $name ====="
    echo "+ $*"
  } >> "$log"
  if "$@" >> "$log" 2>&1; then
    rc=0
  else
    rc=$?
    status="degraded"
  fi
  ended=$(date +%s)
  local dur=$((ended - started))
  if [ "$rc" -eq 0 ]; then
    checks+=("${name}:pass:${dur}s")
  else
    checks+=("${name}:fail:${dur}s")
  fi
  echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) round=$round step=$name rc=$rc duration=${dur}s" >> "$STATE_DIR/rounds.log"
}

ensure_postgres() {
  if ! .venv/bin/python - <<'PY' >/dev/null 2>&1
import os, psycopg
with psycopg.connect(os.environ["TEST_DATABASE_URL"], connect_timeout=3):
    pass
PY
  then
    docker start tc-test-pg >/dev/null 2>&1 || true
    for _ in $(seq 1 15); do
      if .venv/bin/python - <<'PY' >/dev/null 2>&1
import os, psycopg
with psycopg.connect(os.environ["TEST_DATABASE_URL"], connect_timeout=3):
    pass
PY
      then break; fi
      sleep 1
    done
  fi
}

run_step "git_fetch" git fetch origin --quiet
run_step "postgres_ready" ensure_postgres
run_step "ruff" .venv/bin/ruff check main.py commander memory_service tests scripts
run_step "ruff_format" .venv/bin/ruff format --check main.py commander memory_service tests scripts
run_step "mypy" .venv/bin/mypy commander
run_step "frontend_format" npm --prefix frontend run format:check
run_step "frontend_lint" npm --prefix frontend run lint
run_step "frontend_build" npm --prefix frontend run build
run_step "backend_tests" .venv/bin/pytest --cov=commander --cov-report=term-missing -q
run_step "chromium_e2e" bash -c 'cd frontend && npx playwright test'
run_step "bootstrap_e2e" bash -c 'cd frontend && PW_BOOTSTRAP_FIREFOX=1 npm run test:e2e:bootstrap'
run_step "firefox_e2e" bash -c 'cd frontend && npx playwright test --config playwright.cross-browser.config.ts --project=firefox'
run_step "npm_audit" npm --prefix frontend audit --audit-level=high
run_step "pip_audit" .venv/bin/pip-audit --local --skip-editable --timeout 60
run_step "secret_scan" .venv/bin/python scripts/scan_secrets.py
run_step "production_https_smoke" ./scripts/production_https_smoke.sh
if [ "${SKIP_DOCKER:-0}" != "1" ]; then
  run_step "docker_build" docker build -q -t thecommander-browser-smoke:test .
  run_step "docker_browser_smoke" ./scripts/docker_browser_smoke.sh
fi

ended_all=$(date +%s)
head_sha="$(git rev-parse HEAD)"
branch="$(git rev-parse --abbrev-ref HEAD)"
dirty=false
[ -n "$(git status --porcelain)" ] && dirty=true
ci_json="unavailable"
if command -v gh >/dev/null 2>&1; then
  if gh run list --repo RafalW3bCraft/TheCommander --branch "$branch" --limit 1 \
      --json databaseId,status,conclusion,headSha,url >/tmp/tc-round-ci.json 2>/dev/null; then
    ci_json="$(cat /tmp/tc-round-ci.json)"
  fi
fi

python3 - "$out" "$round" "$status" "$stamp" "$branch" "$head_sha" "$dirty" \
  "$((ended_all - start_all))" "$log" "$ci_json" "${checks[@]}" <<'PY'
import json, sys
(out, round_no, status, stamp, branch, head, dirty, duration, log, ci, *checks) = sys.argv[1:]
try:
    ci_value = json.loads(ci)
except Exception:
    ci_value = ci
payload = {
    "round": int(round_no),
    "timestamp": stamp,
    "branch": branch,
    "commit": head,
    "dirty": dirty == "true",
    "status": status,
    "duration_seconds": int(duration),
    "log": log,
    "checks": checks,
    "github_actions": ci_value,
}
with open(out, "w") as f:
    json.dump(payload, f, indent=2)
    f.write("\n")
print(f"round {round_no} {status} {out}")
PY
