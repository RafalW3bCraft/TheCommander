#!/usr/bin/env bash
# Local PRODUCTION=true HTTPS browser smoke with a self-signed certificate.
set -euo pipefail
cd "$(dirname "$0")/.."

TEST_DATABASE_URL="${TEST_DATABASE_URL:-postgresql://watcher:fictional-test-password@127.0.0.1:55432/postgres}"
export TEST_DATABASE_URL
PYTHON_BIN=".venv/bin/python"
UVICORN_BIN=".venv/bin/uvicorn"
[ -x "$PYTHON_BIN" ] || { echo "Python venv missing" >&2; exit 2; }
[ -x "$UVICORN_BIN" ] || { echo "uvicorn missing" >&2; exit 2; }

tmpdir="$(mktemp -d)"
cleanup() {
  if [ -n "${SERVER_PID:-}" ]; then
    kill "$SERVER_PID" 2>/dev/null || true
    wait "$SERVER_PID" 2>/dev/null || true
  fi
  TEST_DATABASE_URL="$TEST_DATABASE_URL" "$PYTHON_BIN" - <<'PY' >/dev/null 2>&1 || true
import os, psycopg
with psycopg.connect(os.environ["TEST_DATABASE_URL"], autocommit=True) as c:
    c.execute("DROP SCHEMA IF EXISTS commander_prod_smoke CASCADE")
PY
  rm -rf "$tmpdir" 2>/dev/null || true
}
trap cleanup EXIT

openssl req -x509 -newkey rsa:2048 -nodes -keyout "$tmpdir/key.pem" -out "$tmpdir/cert.pem" \
  -days 1 -subj "/CN=127.0.0.1" -addext "subjectAltName=IP:127.0.0.1" >/dev/null 2>&1 || \
  openssl req -x509 -newkey rsa:2048 -nodes -keyout "$tmpdir/key.pem" -out "$tmpdir/cert.pem" \
  -days 1 -subj "/CN=127.0.0.1" >/dev/null 2>&1

KEY="$("$PYTHON_BIN" -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())')"
TOKEN="$("$PYTHON_BIN" -c 'import secrets; print(secrets.token_urlsafe(40))')"

PRODUCTION=true APP_ORIGIN=https://127.0.0.1:8443 \
DATABASE_URL="$TEST_DATABASE_URL" DATABASE_SCHEMA=commander_prod_smoke \
ENCRYPTION_KEY="$KEY" BOOTSTRAP_TOKEN="$TOKEN" DATABASE_NOTES=true \
DOCUMENT_INTELLIGENCE_ENABLED=false SANDBOX_ENABLED=false \
WORKSPACE_ROOT=".runtime/prod-smoke-notes" \
"$UVICORN_BIN" commander.api:create_app --factory --host 127.0.0.1 --port 8443 \
  --ssl-keyfile "$tmpdir/key.pem" --ssl-certfile "$tmpdir/cert.pem" --no-access-log \
  >"$tmpdir/server.log" 2>&1 &
SERVER_PID=$!

for _ in $(seq 1 30); do
  if curl -sk https://127.0.0.1:8443/health/ready >/dev/null; then
    break
  fi
  sleep 1
done
if ! curl -sk https://127.0.0.1:8443/health/ready >/dev/null; then
  echo "Production HTTPS server did not become ready" >&2
  tail -20 "$tmpdir/server.log" >&2 || true
  exit 1
fi

(
  cd frontend
  BASE_URL=https://127.0.0.1:8443 BOOTSTRAP_TOKEN="$TOKEN" \
    node scripts/production_https_smoke.mjs
) | tee docs/evidence/production-https-smoke.json
