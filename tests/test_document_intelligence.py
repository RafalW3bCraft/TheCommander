"""BharatGen Document Intelligence backend and security regression tests."""

from __future__ import annotations

import io
import json
from decimal import Decimal

import httpx
import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from commander.api import create_app
from commander.auth import hasher
from commander.db import Database
from commander.document_intelligence.adapters import TestDoubleAdapter, build_adapter
from commander.document_intelligence.adapters.patram_http import PatramHTTPAdapter
from commander.document_intelligence.arithmetic import run_arithmetic_checks
from commander.document_intelligence.contracts import PatramExtraction
from commander.document_intelligence.normalization import parse_amount
from commander.document_intelligence.policy import decide
from commander.document_intelligence.verification import QualityAssessment, verify_extraction
from commander.document_intelligence.worker import DocumentWorker
from commander.errors import DomainError


def bill_png() -> bytes:
    image = Image.new("RGB", (1000, 700), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 999, 180), fill="black")
    draw.rectangle((0, 520, 999, 699), fill="black")
    draw.text((40, 240), "FICTIONAL REPAIR SHOP", fill="black")
    draw.text((40, 320), "INVOICE NO: TEST-001", fill="black")
    draw.text((40, 400), "GRAND TOTAL: Rs 1,234.00", fill="white")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


CLEAN_FULL = {
    "found": True,
    "abstain": False,
    "document_type": "invoice",
    "supplier_name": "Fictional Repair Shop",
    "invoice_number": "TEST-001",
    "invoice_date": "2026-12-21",
    "currency": "INR",
    "line_items": [
        {
            "description": "Brake pad",
            "quantity": "2",
            "unit_price": "500.00",
            "line_total": "1000.00",
        },
        {
            "description": "Oil filter",
            "quantity": "1",
            "unit_price": "100.00",
            "line_total": "100.00",
        },
    ],
    "subtotal": "1100.00",
    "discount": None,
    "taxes": [{"label": "GST", "rate": "18%", "amount": "198.00"}],
    "additional_charges": None,
    "round_off": "-64.00",
    "grand_total": "1234.00",
    "final_total_label": "GRAND TOTAL",
    "evidence_text": "GRAND TOTAL: Rs 1,234.00",
    "bbox": {"x0": 0.05, "y0": 0.75, "x1": 0.75, "y1": 0.90},
}
CLEAN_FOCUSED = {
    "found": True,
    "abstain": False,
    "document_type": "invoice",
    "currency": "INR",
    "grand_total": "1234.00",
    "final_total_label": "GRAND TOTAL",
    "evidence_text": "GRAND TOTAL: Rs 1,234.00",
}


def doc_settings(settings, **updates):
    return settings.model_copy(
        update={
            "document_intelligence_enabled": True,
            "document_adapter": "test_double",
            **updates,
        }
    )


def bootstrap(client, settings):
    response = client.post(
        "/api/auth/bootstrap",
        json={
            "username": "doc-owner",
            "password": "fictional-test-password",
            "token": settings.bootstrap_token,
        },
    )
    assert response.status_code == 200, response.text
    client.headers["X-CSRF-Token"] = response.json()["csrf"]
    return response.json()["owner_id"]


def upload(client, project_id, data=None, name="bill.png", content_type="image/png"):
    return client.post(
        "/api/documents",
        data={"project_id": project_id},
        files={"file": (name, data or bill_png(), content_type)},
    )


def test_indian_amount_normalization_and_ambiguity():
    parsed = parse_amount("Rs. 1,23,456.78")
    assert parsed.currency == "INR"
    assert parsed.value == Decimal("123456.78")
    assert parsed.minor_units == 12345678
    assert not parsed.ambiguous
    ambiguous = parse_amount("12,50")
    assert ambiguous.ambiguous
    assert parse_amount("1,234").minor_units == 123400
    assert parse_amount("₹ 1,234/-").minor_units == 123400


def test_arithmetic_checks_accept_consistent_bill():
    extraction = PatramExtraction.model_validate(CLEAN_FULL)
    checks = run_arithmetic_checks(extraction, "INR")
    assert all(check.status in ("pass", "not_applicable") for check in checks), checks


def test_policy_accept_review_and_abstain():
    full = PatramExtraction.model_validate(CLEAN_FULL)
    focused = PatramExtraction.model_validate(CLEAN_FOCUSED)
    accepted = decide(verify_extraction(full, focused, QualityAssessment(contrast=100)))
    assert accepted.status == "ACCEPT"
    disagreed = PatramExtraction.model_validate({**CLEAN_FOCUSED, "grand_total": "1,299.00"})
    reviewed = decide(verify_extraction(full, disagreed, QualityAssessment(contrast=100)))
    assert reviewed.status == "REVIEW"
    missing = PatramExtraction.model_validate(
        {"found": False, "abstain": True, "document_type": "unknown"}
    )
    abstained = decide(verify_extraction(missing, None, QualityAssessment(contrast=100)))
    assert abstained.status == "ABSTAIN"


def test_patram_http_adapter_vllm_and_transformers_contract():
    payload = json.dumps(CLEAN_FULL)

    def handler(request):
        if request.url.path.endswith("/chat/completions"):
            return httpx.Response(
                200,
                json={"choices": [{"message": {"content": payload}, "finish_reason": "stop"}]},
            )
        if request.url.path.endswith("/read"):
            return httpx.Response(
                200,
                json={
                    "text": payload,
                    "model": "bharatgenai/Patram1.5-7B",
                    "revision": "pinned-sha",
                },
            )
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    for mode, url in (
        ("patram_vllm", "http://127.0.0.1:9000/v1"),
        ("patram_transformers", "http://127.0.0.1:9001"),
    ):
        adapter = PatramHTTPAdapter(
            mode=mode,
            base_url=url,
            model="bharatgenai/Patram1.5-7B",
            revision="pinned-sha",
            transport=transport,
        )
        result = adapter.read(bill_png(), "image/png", "prompt", "full")
        assert result.parsed is not None
        assert result.parsed.grand_total == "1234.00"
        assert result.adapter_kind == mode
        assert result.model_revision == "pinned-sha"


def test_factory_refuses_test_double_in_production(settings):
    production = doc_settings(
        settings,
        production=True,
        app_origin="https://netzah.tech",
        document_adapter="test_double",
    )
    with pytest.raises(DomainError):
        build_adapter(production)


def test_document_upload_worker_review_export_and_owner_isolation(settings):
    configured = doc_settings(settings)
    with TestClient(create_app(configured)) as client:
        bootstrap(client, configured)
        project = client.get("/api/projects").json()[0]
        response = upload(client, project["id"])
        assert response.status_code == 200, response.text
        job = response.json()
        assert job["status"] == "queued"
        assert job["media_type"] == "image/png"
        worker = DocumentWorker(
            configured,
            TestDoubleAdapter(default_full=CLEAN_FULL, default_focused=CLEAN_FOCUSED),
        )
        assert worker.tick() is True
        detail = client.get("/api/documents/" + job["id"]).json()
        assert detail["status"] == "succeeded", detail
        assert detail["decision_status"] == "ACCEPT"
        assert detail["decision_value"] == "1234.00"
        assert len(detail["reads"]) == 2
        assert len(detail["assets"]) == 2
        assert any(item["field_name"] == "grand_total" for item in detail["extractions"])
        assert all(check["status"] in ("pass", "not_applicable") for check in detail["checks"])
        decision_id = detail["decisions"][0]["id"]
        for invalid in ("12,50", "USD 50"):
            rejected = client.post(
                "/api/documents/" + job["id"] + "/review",
                json={
                    "decision_id": decision_id,
                    "action": "correct",
                    "corrected_value": invalid,
                    "corrected_currency": "INR",
                },
            )
            assert rejected.status_code == 422
        review = client.post(
            "/api/documents/" + job["id"] + "/review",
            json={
                "decision_id": decision_id,
                "action": "correct",
                "corrected_value": "1,250.00",
                "corrected_currency": "INR",
                "note": "Human checked printed line",
            },
        )
        assert review.status_code == 200, review.text
        reviewed = review.json()
        assert reviewed["human_corrected"] is True
        assert reviewed["reviews"][0]["corrected_value"] == "1250.00"
        assert reviewed["decisions"][0]["status"] == "ACCEPT"
        page = client.get("/api/documents/" + job["id"] + "/pages/1")
        assert page.status_code == 200 and page.content.startswith(b"\x89PNG")
        original = client.get("/api/documents/" + job["id"] + "/original")
        assert original.status_code == 200
        assert "attachment" in original.headers["content-disposition"]
        exported = client.get("/api/documents/" + job["id"] + "/export")
        assert exported.status_code == 200
        assert "Human corrections" in exported.json()["disclaimer"]
        status = client.get("/api/documents/status").json()
        assert status["test_double"] is True
        assert status["worker_online"] is True
        foreign = Database(configured).one(
            "INSERT INTO owners(username,password_hash) VALUES (%s,%s) RETURNING id",
            ("foreign-doc-owner", hasher.hash("fictional-password")),
        )
        assert foreign["id"]
    with TestClient(create_app(configured)) as other:
        login = other.post(
            "/api/auth/login",
            json={"username": "foreign-doc-owner", "password": "fictional-password"},
        )
        assert login.status_code == 200
        other.headers["X-CSRF-Token"] = login.json()["csrf"]
        assert other.get("/api/documents/" + job["id"]).status_code == 404


def test_document_upload_validation_and_abstain(settings):
    configured = doc_settings(settings)
    with TestClient(create_app(configured)) as client:
        bootstrap(client, configured)
        project = client.get("/api/projects").json()[0]
        invalid = upload(client, project["id"], b"not an image", "bad.txt", "text/plain")
        assert invalid.status_code == 422
        missing = client.post(
            "/api/documents",
            data={"project_id": project["id"]},
            files={"file": ("bill.png", bill_png(), "image/png")},
            headers={"X-CSRF-Token": "wrong"},
        )
        assert missing.status_code == 403
        accepted = upload(client, project["id"])
        assert accepted.status_code == 200
        worker = DocumentWorker(
            configured,
            TestDoubleAdapter(
                default_full={"found": False, "abstain": True, "document_type": "unknown"},
                default_focused={"found": False, "abstain": True, "document_type": "unknown"},
            ),
        )
        worker.tick()
        detail = client.get("/api/documents/" + accepted.json()["id"]).json()
        assert detail["status"] == "succeeded"
        assert detail["decision_status"] == "ABSTAIN"


def test_document_infrastructure_failure_is_failed_not_abstain(settings):
    configured = doc_settings(settings)

    class BrokenAdapter:
        adapter_kind = "test_double"
        model_id = "broken"
        model_revision = "test-double"

        def read(self, image, media_type, prompt, phase):
            raise DomainError("Patram runtime unavailable", 503, "patram_unavailable")

    with TestClient(create_app(configured)) as client:
        bootstrap(client, configured)
        project = client.get("/api/projects").json()[0]
        job = upload(client, project["id"]).json()
        DocumentWorker(configured, BrokenAdapter()).tick()
        detail = client.get("/api/documents/" + job["id"]).json()
        assert detail["status"] == "failed"
        assert detail["decision_status"] is None
        assert "Patram runtime unavailable" in detail["error"]


def test_pdf_rendering_and_page_limit(settings):
    from commander.document_intelligence.preprocessing import render_pages

    image = Image.new("RGB", (700, 500), "white")
    buffer = io.BytesIO()
    image.save(buffer, format="PDF", save_all=True, append_images=[image.copy()])
    pages = render_pages(buffer.getvalue(), "application/pdf", 5, 25_000_000)
    assert len(pages) == 2
    assert pages[0].media_type == "image/png"
    with pytest.raises(DomainError):
        render_pages(buffer.getvalue(), "application/pdf", 1, 25_000_000)


def test_document_worker_recovers_expired_lease_and_cancel_route(settings):
    configured = doc_settings(settings)
    with TestClient(create_app(configured)) as client:
        bootstrap(client, configured)
        project = client.get("/api/projects").json()[0]
        job = upload(client, project["id"]).json()
        db = Database(configured)
        token = db.one("SELECT gen_random_uuid() AS id")["id"]
        db.one(
            "UPDATE document_jobs SET status='running',lease_token=%s,lease_until=now()-interval '1 minute',attempts=1 WHERE id=%s RETURNING id",
            (token, job["id"]),
        )
        worker = DocumentWorker(configured, TestDoubleAdapter())
        worker.recover()
        recovered = client.get("/api/documents/" + job["id"]).json()
        assert recovered["status"] == "queued"
        cancelled = client.post("/api/documents/" + job["id"] + "/cancel")
        assert cancelled.status_code == 200
        assert cancelled.json()["status"] == "cancelled"


def test_document_review_accept_and_reject_are_recorded(settings):
    configured = doc_settings(settings)
    with TestClient(create_app(configured)) as client:
        bootstrap(client, configured)
        project = client.get("/api/projects").json()[0]
        job = upload(client, project["id"]).json()
        DocumentWorker(
            configured,
            TestDoubleAdapter(default_full=CLEAN_FULL, default_focused=CLEAN_FOCUSED),
        ).tick()
        detail = client.get("/api/documents/" + job["id"]).json()
        decision_id = detail["decisions"][0]["id"]
        accepted = client.post(
            "/api/documents/" + job["id"] + "/review",
            json={"decision_id": decision_id, "action": "accept", "note": "Looks right"},
        )
        assert accepted.status_code == 200
        assert accepted.json()["reviews"][0]["action"] == "accept"
        duplicate = client.post(
            "/api/documents/" + job["id"] + "/review",
            json={"decision_id": decision_id, "action": "reject"},
        )
        assert duplicate.status_code == 409


def test_project_with_document_cannot_be_deleted(settings):
    configured = doc_settings(settings)
    with TestClient(create_app(configured)) as client:
        bootstrap(client, configured)
        project = client.post("/api/projects", json={"name": "Repair receipts"}).json()
        job = upload(client, project["id"])
        assert job.status_code == 200
        result = client.delete(
            "/api/projects/" + project["id"], params={"revision": project["revision"]}
        )
        assert result.status_code == 409
        assert client.get("/api/documents/" + job.json()["id"]).status_code == 200


@pytest.mark.parametrize(
    "reply",
    [
        {"text": "{}"},
        {"text": "{}", "model": "other", "revision": "pinned"},
        {"text": "{}", "model": "patram", "revision": "other"},
    ],
)
def test_private_read_must_confirm_model_and_revision(reply):
    adapter = PatramHTTPAdapter(
        mode="patram_transformers",
        base_url="https://runtime.invalid",
        model="patram",
        revision="pinned",
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json=reply)),
    )
    with pytest.raises(DomainError, match="Unexpected Patram"):
        adapter.read(bill_png(), "image/png", "prompt", "full")


def test_cancel_during_focused_read_never_publishes_a_decision(settings):
    configured = doc_settings(settings)
    with TestClient(create_app(configured)) as client:
        bootstrap(client, configured)
        project = client.get("/api/projects").json()[0]
        job = upload(client, project["id"]).json()
        path = "/api/documents/" + job["id"]

        class CancelOnCrop(TestDoubleAdapter):
            def read(self, image, media_type, prompt, phase):
                if phase == "focused":
                    assert client.post(path + "/cancel").status_code == 200
                return super().read(image, media_type, prompt, phase)

        worker = DocumentWorker(
            configured, CancelOnCrop(default_full=CLEAN_FULL, default_focused=CLEAN_FOCUSED)
        )
        worker.tick()
        detail = client.get(path).json()
        assert detail["status"] == "cancelled"
        assert detail["decisions"] == detail["checks"] == detail["reads"] == []


def test_disabled_worker_does_not_advertise_readiness(settings):
    worker = DocumentWorker(settings)
    worker.db.migrate()
    worker.heartbeat()
    assert worker.db.one("SELECT count(*) AS n FROM document_worker_heartbeats")["n"] == 0


def test_live_worker_requires_runtime_key_and_pinned_revision(settings):
    live = doc_settings(
        settings,
        document_adapter="patram_transformers",
        patram_base_url="https://runtime.invalid",
        patram_model_revision="a" * 40,
    )
    with pytest.raises(DomainError, match="PATRAM_API_KEY"):
        DocumentWorker(live)
    with pytest.raises(ValueError, match="PATRAM_MODEL_REVISION"):
        type(settings)(**{**live.model_dump(), "patram_model_revision": "main"})


def test_partial_evidence_rolls_back_if_checks_cannot_be_saved(settings, monkeypatch):
    from commander.document_intelligence import pipeline

    def fail_to_save(*args):
        raise RuntimeError("simulated storage failure")

    monkeypatch.setattr(pipeline, "_insert_checks", fail_to_save)
    configured = doc_settings(settings)
    with TestClient(create_app(configured)) as client:
        bootstrap(client, configured)
        project = client.get("/api/projects").json()[0]
        job = upload(client, project["id"]).json()
        DocumentWorker(
            configured, TestDoubleAdapter(default_full=CLEAN_FULL, default_focused=CLEAN_FOCUSED)
        ).tick()
        detail = client.get("/api/documents/" + job["id"]).json()
        assert detail["status"] == "failed"
        assert detail["decisions"] == detail["reads"] == detail["extractions"] == []
