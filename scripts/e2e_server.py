"""Explicit offline browser-test server; never part of production packaging."""

import atexit
import json
import os
import threading
import uuid
from pathlib import Path

import httpx
import psycopg
from cryptography.fernet import Fernet
from psycopg import sql

from commander.api import create_app
from commander.auth import hasher
from commander.db import Database
from commander.settings import Settings
from commander.worker import Worker
from scripts.e2e_isolation import isolate_client
from scripts.test_database import require_test_database_url

schema = "test_e2e_" + uuid.uuid4().hex
settings = Settings(
    _env_file=None,
    database_url=require_test_database_url(),
    database_schema=schema,
    encryption_key=Fernet.generate_key().decode(),
    bootstrap_token="test-only-bootstrap-token-not-used-in-production",
    workspace_root=Path(".runtime") / schema,
    app_origin=os.environ.get("E2E_APP_ORIGIN", "http://127.0.0.1:8010"),
    api_rate_limit_per_minute=5000,
    nebius_api_key="offline-test-credential",
    github_token="offline-test-credential",
    github_repository="invalid-repository",
    anthropic_api_key="",
    openai_api_key="",
    vultr_api_key="",
    tavily_api_key="",
)
db = Database(settings)
db.migrate()
# Separate suites exercise real per-owner limits without sharing their request
# budget. Production throttling remains unchanged.
if os.environ.get("E2E_BOOTSTRAP_ONLY") != "1":
    for username in ("browser-owner", "upgrade-browser-owner"):
        db.one(
            "INSERT INTO owners(username,password_hash,role) VALUES (%s,%s,'operator') RETURNING id",
            (username, hasher.hash("fictional-browser-password")),
        )
issues = []


def vendor(request):
    body = json.loads(request.content) if request.content else {}
    path = request.url.path
    if path.endswith("/models"):
        return httpx.Response(200, json={"data": [{"id": settings.nebius_model}]})
    if path.endswith("/chat/completions"):
        tools = [t["function"]["name"] for t in body.get("tools", [])]
        research = "propose_issue" in tools and "save_note" not in tools
        if research:
            message = {
                "tool_calls": [
                    {
                        "id": "test-call",
                        "type": "function",
                        "function": {
                            "name": "propose_issue",
                            "arguments": json.dumps(
                                {
                                    "title": "Improve retry safety",
                                    "body": "Use bounded retries. Evidence: https://docs.python.org/3/",
                                }
                            ),
                        },
                    }
                ]
            }
        else:
            message = {
                "content": "Offline browser fixture: review the retry tests and document the next step."
            }
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"message": message, "finish_reason": "tool_calls" if research else "stop"}
                ],
                "usage": {"prompt_tokens": 30, "completion_tokens": 20, "total_tokens": 50},
            },
        )
    if path == "/search":
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "url": "https://docs.python.org/3/",
                        "title": "Python documentation",
                        "content": "Explicit error handling.",
                    }
                ]
            },
        )
    if path.endswith("/issues") and request.method == "POST":
        issue = {
            "number": len(issues) + 1,
            "title": body["title"],
            "body": body["body"],
            "html_url": f"https://github.com/fictional/browser/issues/{len(issues) + 1}",
        }
        issues.append(issue)
        return httpx.Response(201, json=issue)
    if "/issues/" in path:
        return httpx.Response(200, json=issues[-1])
    if path.endswith("/issues"):
        return httpx.Response(200, json=issues)
    return httpx.Response(200, json={"full_name": "fictional/browser"})


transport = httpx.MockTransport(vendor)
app = create_app(settings, transport)
app.middleware("http")(isolate_client)
stop = threading.Event()


# A real background worker loop, independent of browser requests. The same
# process hosts the test transport; production runs a separate worker process.
def loop():
    worker = Worker(settings, transport)
    while not stop.wait(0.5):
        worker.tick()


threading.Thread(target=loop, daemon=True).start()


def cleanup():
    stop.set()
    with psycopg.connect(settings.database_url) as conn:
        conn.execute(sql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(sql.Identifier(schema)))


atexit.register(cleanup)
