"""Regression coverage for lifecycle, context, isolation and security hardening."""

import json
import threading
import time
from datetime import datetime, timedelta, timezone

import pytest
from cryptography.fernet import Fernet
from pydantic import ValidationError
from test_workflows import app as workflow_app
from test_workflows import proposal

from commander.api import create_app
from commander.connections import owner_lock
from commander.db import Database
from commander.db import json as db_json
from commander.errors import DomainError
from commander.notes import note_store
from commander.runs import cancel
from commander.schedules import dispatch_due
from commander.settings import Settings
from commander.worker import Worker

app = workflow_app


def test_large_evidence_is_bounded_before_inference(app, settings):
    client, vendor, owner, db = app
    vendor.large_evidence = True
    created = client.post(
        "/api/runs",
        json={"skill": "engineering-briefing", "prompt": "Review retry handling"},
    )
    assert created.status_code == 200, created.text
    run = created.json()
    Worker(settings, vendor.transport()).tick()
    detail = client.get("/api/runs/" + run["id"]).json()
    assert detail["status"] == "succeeded", detail
    payload = [call[2] for call in vendor.calls if call[1].endswith("/chat/completions")][-1]
    assert len(json.dumps(payload["messages"])) <= settings.max_context_chars
    assert any(event["kind"] == "context_reduced" for event in detail["events"])


def test_bad_schedule_is_quarantined_without_blocking_valid_schedule(app, settings):
    client, vendor, owner, db = app
    due = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()
    created = client.post(
        "/api/schedules",
        json={"skill": "follow-through", "prompt": "Valid scheduled task", "next_at": due},
    )
    assert created.status_code == 200, created.text
    bad = db.one(
        """INSERT INTO schedules(owner_id,skill,prompt,timezone,next_at,project_id)
           SELECT %s,'retired-skill','Legacy row','UTC',now()-interval '2 minutes',id
           FROM projects WHERE owner_id=%s AND is_default RETURNING id""",
        (owner, owner),
    )
    dispatch_due(db, settings)
    valid_runs = db.all("SELECT id FROM runs WHERE schedule_id=%s", (created.json()["id"],))
    assert len(valid_runs) == 1
    quarantined = db.one("SELECT paused,revision FROM schedules WHERE id=%s", (bad["id"],))
    assert quarantined["paused"] is True
    assert quarantined["revision"] == 2


def test_cancel_while_action_executing_keeps_uncertain_reconciliation(app):
    client, vendor, owner, db = app
    run = client.post(
        "/api/runs", json={"skill": "conversation", "mode": "automate", "prompt": "Write issue"}
    ).json()
    token = db.one("SELECT gen_random_uuid() AS id")["id"]
    db.one(
        "UPDATE runs SET status='running',lease_token=%s,lease_until=now()+interval '1 hour' WHERE id=%s RETURNING id",
        (token, run["id"]),
    )
    action = db.one(
        """INSERT INTO actions(owner_id,run_id,tool,arguments,args_hash,connection_revision,status)
           VALUES (%s,%s,'github_create_issue',%s,%s,1,'executing') RETURNING id""",
        (
            owner,
            run["id"],
            db_json(
                {
                    "repository": "fictional/project",
                    "title": "Title",
                    "body": "Body",
                    "correlation_marker": "<!-- test -->",
                }
            ),
            "0" * 64,
        ),
    )
    result = cancel(db, owner, run["id"])
    assert result["status"] == "uncertain"
    assert result["error"]
    action_row = db.one("SELECT status,error FROM actions WHERE id=%s", (action["id"],))
    assert action_row["status"] == "uncertain"
    assert action_row["error"]


def test_mixed_case_github_repository_confirms_canonical_url(app, settings):
    client, vendor, owner, db = app
    db.one(
        "UPDATE connections SET config=config || %s WHERE owner_id=%s AND kind='github' RETURNING kind",
        (db_json({"repository": "Fictional/Project"}), owner),
    )
    proposal(vendor)
    created = client.post(
        "/api/runs",
        json={"skill": "research-to-action", "prompt": "Propose an issue"},
    ).json()
    Worker(settings, vendor.transport()).tick()
    waiting = client.get("/api/runs/" + created["id"]).json()
    assert waiting["status"] == "waiting_approval"
    action = waiting["actions"][0]
    approved = client.post(
        "/api/actions/" + action["id"] + "/approve", json={"args_hash": action["args_hash"]}
    )
    assert approved.status_code == 200, approved.text
    Worker(settings, vendor.transport()).tick()
    completed = client.get("/api/runs/" + created["id"]).json()
    assert completed["status"] == "succeeded"
    assert completed["actions"][0]["receipt"]["url"] == (
        "https://github.com/fictional/project/issues/42"
    )


def test_project_delete_reports_conflict_for_retained_index_tombstone(app):
    client, vendor, owner, db = app
    project = client.post("/api/projects", json={"name": "Disposable"}).json()
    memory = client.post(
        "/api/memory",
        json={"project_id": project["id"], "key": "Temporary", "content": "Remove me"},
    )
    assert memory.status_code == 200
    assert client.delete("/api/memory/" + memory.json()["id"]).status_code == 200
    response = client.delete(
        "/api/projects/" + project["id"], params={"revision": project["revision"]}
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


def test_quoted_citation_and_uppercase_domain_are_accepted(app, settings):
    client, vendor, owner, db = app
    connections = client.get("/api/connections").json()
    tavily = next(item for item in connections if item["kind"] == "tavily")
    saved = client.put(
        "/api/connections/tavily",
        json={
            "revision": tavily["revision"],
            "secret": "fixture-canary-secret",
            "domains": ["Docs.Python.org"],
        },
    )
    assert saved.status_code == 200, saved.text
    assert next(item for item in saved.json() if item["kind"] == "tavily")["config"]["domains"] == [
        "docs.python.org"
    ]
    vendor.citation_text = 'See "https://docs.python.org/3/" for details.'
    created = client.post(
        "/api/runs", json={"skill": "conversation", "mode": "research", "prompt": "Find docs"}
    ).json()
    Worker(settings, vendor.transport()).tick()
    detail = client.get("/api/runs/" + created["id"]).json()
    assert detail["status"] == "succeeded", detail


def test_connection_change_fails_queued_approved_run(app, settings):
    client, vendor, owner, db = app
    proposal(vendor)
    created = client.post(
        "/api/runs",
        json={"skill": "research-to-action", "prompt": "Propose an issue"},
    ).json()
    Worker(settings, vendor.transport()).tick()
    waiting = client.get("/api/runs/" + created["id"]).json()
    action = waiting["actions"][0]
    assert (
        client.post(
            "/api/actions/" + action["id"] + "/approve", json={"args_hash": action["args_hash"]}
        ).status_code
        == 200
    )
    assert client.delete("/api/connections/github").status_code == 200
    before = len(vendor.completions)
    Worker(settings, vendor.transport()).tick()
    final = client.get("/api/runs/" + created["id"]).json()
    assert final["status"] == "failed"
    assert len(vendor.completions) == before


def test_production_origin_must_be_exact_https_origin():
    key = Fernet.generate_key().decode()
    common = {
        "_env_file": None,
        "database_url": "postgresql://user:pass@127.0.0.1:5432/test",
        "encryption_key": key,
        "bootstrap_token": "x" * 40,
        "production": True,
    }
    Settings(**common, app_origin="https://netzah.tech")
    for bad in ("https://netzah.tech/", "https://netzah.tech/path", "http://netzah.tech"):
        with pytest.raises(ValidationError):
            Settings(**common, app_origin=bad)


def test_owner_lock_waits_for_existing_session_lock(settings):
    db = Database(settings)
    db.migrate()
    owner = db.one(
        "INSERT INTO owners(username,password_hash) VALUES ('lock-owner','x') RETURNING id"
    )["id"]
    acquired = []
    with db.connect() as hold:
        hold.execute("SELECT pg_advisory_lock(hashtextextended(%s, 719))", (str(owner),))
        thread = threading.Thread(target=lambda: _acquire_lock(db, owner, acquired), daemon=True)
        thread.start()
        time.sleep(0.3)
        assert thread.is_alive()
        hold.execute("SELECT pg_advisory_unlock(hashtextextended(%s, 719))", (str(owner),))
        thread.join(timeout=3)
    assert acquired == [True]


def test_database_notes_are_durable_and_exclusive(settings):
    configured = settings.model_copy(update={"database_notes": True})
    db = Database(configured)
    db.migrate()
    owner = db.one(
        "INSERT INTO owners(username,password_hash) VALUES ('db-notes-owner','x') RETURNING id"
    )["id"]
    store = note_store(db, configured, owner)
    assert store.write("safe.md", "hello")["verified"] is True
    with pytest.raises(DomainError):
        store.write("safe.md", "overwrite")
    assert store.read("safe.md") == "hello"
    assert store.list()[0]["name"] == "safe.md"
    assert store.check() is True


def _acquire_lock(db, owner, acquired):
    with owner_lock(db, owner):
        acquired.append(True)


def test_api_rate_limit_setting_is_enforced(settings):
    from fastapi.testclient import TestClient

    configured = settings.model_copy(update={"api_rate_limit_per_minute": 10})
    with TestClient(create_app(configured)) as client:
        response = client.post(
            "/api/auth/bootstrap",
            json={
                "username": "rate-owner",
                "password": "fictional-test-password",
                "token": configured.bootstrap_token,
            },
        )
        assert response.status_code == 200
        for _ in range(10):
            assert client.get("/api/auth/me").status_code == 200
        limited = client.get("/api/auth/me")
        assert limited.status_code == 429
        assert limited.json()["error"]["code"] == "rate_limited"
