"""Explicit offline browser-test server; never part of production packaging."""

import atexit
import hashlib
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
from commander.document_intelligence.adapters import TestDoubleAdapter
from commander.document_intelligence.contracts import BoundingBox
from commander.document_intelligence.preprocessing import focused_crop, render_pages
from commander.document_intelligence.worker import DocumentWorker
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
    document_intelligence_enabled=True,
    document_adapter="test_double",
    api_rate_limit_per_minute=5000,
)
db = Database(settings)
db.migrate()


def _scripted_adapter():
    clean_full = {
        "found": True,
        "abstain": False,
        "document_type": "invoice",
        "supplier_name": "Fictional Motors 42",
        "invoice_number": "DEMO-0001",
        "invoice_date": "2026-12-21",
        "currency": "INR",
        "line_items": [
            {
                "description": "Fictional repair part",
                "quantity": "1",
                "unit_price": "1100.00",
                "line_total": "1100.00",
            }
        ],
        "subtotal": "1100.00",
        "discount": None,
        "taxes": [{"label": "GST", "rate": "18%", "amount": "198.00"}],
        "additional_charges": None,
        "round_off": None,
        "grand_total": "1298.00",
        "cash_tendered": None,
        "change": None,
        "payment_info": None,
        "final_total_label": "GRAND TOTAL",
        "evidence_text": "GRAND TOTAL: Rs 1,298.00",
        "bbox": {"x0": 0.03, "y0": 0.46, "x1": 0.75, "y1": 0.60},
        "notes": None,
    }
    clean_focused = {
        "found": True,
        "abstain": False,
        "document_type": "invoice",
        "currency": "INR",
        "grand_total": "1298.00",
        "final_total_label": "GRAND TOTAL",
        "evidence_text": "GRAND TOTAL: Rs 1,298.00",
    }
    inconsistent_full = {
        **clean_full,
        "supplier_name": "Fictional Parts 77",
        "invoice_number": "DEMO-0002",
        "taxes": [{"label": "GST", "rate": "18%", "amount": "250.00"}],
        "grand_total": "1350.00",
        "evidence_text": "GRAND TOTAL: Rs 1,350.00",
    }
    inconsistent_focused = {
        **clean_focused,
        "grand_total": "1350.00",
        "evidence_text": "GRAND TOTAL: Rs 1,350.00",
    }
    responses = {}
    for filename, full, focused in (
        ("clean_bill.png", clean_full, clean_focused),
        ("inconsistent_bill.png", inconsistent_full, inconsistent_focused),
    ):
        raw = (Path("hackathons/bharatgen/examples") / filename).read_bytes()
        page = render_pages(raw, "image/png", 5, 25_000_000)[0]
        bbox = BoundingBox.model_validate(full["bbox"])
        crop, _ = focused_crop(page, bbox)
        responses[(hashlib.sha256(page.data).hexdigest(), "full")] = full
        responses[(hashlib.sha256(crop).hexdigest(), "focused")] = focused
    return TestDoubleAdapter(responses=responses)


document_adapter = _scripted_adapter()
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
    document_worker = DocumentWorker(settings, document_adapter)
    while not stop.wait(0.5):
        worker.tick()
        document_worker.tick()


threading.Thread(target=loop, daemon=True).start()


def cleanup():
    stop.set()
    with psycopg.connect(settings.database_url) as conn:
        conn.execute(sql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(sql.Identifier(schema)))


atexit.register(cleanup)
