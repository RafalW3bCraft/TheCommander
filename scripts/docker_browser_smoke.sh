#!/usr/bin/env bash
# Build-independent browser smoke against the production image + isolated PostgreSQL.
set -euo pipefail
cd "$(dirname "$0")/.."

PYTHON_BIN=".venv/bin/python"
TEST_DATABASE_URL="${TEST_DATABASE_URL:-postgresql://watcher:fictional-test-password@127.0.0.1:55432/postgres}"
IMAGE="${IMAGE:-thecommander-browser-smoke:test}"
SCHEMA="commander_browser_smoke"

cleanup() {
  docker rm -f tc-browser-smoke tc-browser-docworker >/dev/null 2>&1 || true
  TEST_DATABASE_URL="$TEST_DATABASE_URL" SCHEMA="$SCHEMA" "$PYTHON_BIN" - <<'PY' >/dev/null 2>&1 || true
import os, psycopg
with psycopg.connect(os.environ["TEST_DATABASE_URL"], autocommit=True) as c:
    c.execute(f'DROP SCHEMA IF EXISTS {os.environ["SCHEMA"]} CASCADE')
PY
}
trap cleanup EXIT

KEY="$("$PYTHON_BIN" -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())')"
TOKEN="$("$PYTHON_BIN" -c 'import secrets; print(secrets.token_urlsafe(40))')"
ENVV=(-e PORT=18001 -e "DATABASE_URL=$TEST_DATABASE_URL" -e "DATABASE_SCHEMA=$SCHEMA"
  -e "ENCRYPTION_KEY=$KEY" -e "BOOTSTRAP_TOKEN=$TOKEN"
  -e APP_ORIGIN=http://127.0.0.1:18001 -e PRODUCTION=false -e DATABASE_NOTES=true
  -e DOCUMENT_INTELLIGENCE_ENABLED=true -e DOCUMENT_ADAPTER=test_double)

docker rm -f tc-browser-smoke tc-browser-docworker >/dev/null 2>&1 || true
docker run -d --name tc-browser-smoke --network host "${ENVV[@]}" "$IMAGE" >/dev/null
docker run -d --name tc-browser-docworker --network host "${ENVV[@]}" "$IMAGE" \
  python -m commander.document_intelligence.worker >/dev/null
for _ in $(seq 1 30); do
  if curl -sf http://127.0.0.1:18001/health/ready >/dev/null; then break; fi
  sleep 1
done
curl -sf http://127.0.0.1:18001/health/ready >/dev/null

(
  cd frontend
  BASE_URL=http://127.0.0.1:18001 BOOTSTRAP_TOKEN="$TOKEN" DOCUMENTS=1 \
    SHOT_DIR=../docs/evidence node scripts/docker_browser_smoke.mjs
) | tee docs/evidence/docker-browser-smoke.json
