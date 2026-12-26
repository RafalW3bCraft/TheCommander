"""Document processing pipeline shared by the worker and evaluation harness."""

from __future__ import annotations

import hashlib
import time
from typing import Any

from commander.db import json as db_json
from commander.document_intelligence.adapters.base import PatramAdapter, PatramResult
from commander.document_intelligence.contracts import (
    ParsedAmount,
    PatramExtraction,
    VerificationCheck,
)
from commander.document_intelligence.policy import decide
from commander.document_intelligence.preprocessing import (
    PageImage,
    assess_quality,
    focused_crop,
    render_pages,
)
from commander.document_intelligence.prompts import (
    FOCUSED_PROMPT,
    FOCUSED_PROMPT_VERSION,
    FULL_PROMPT,
    PROMPT_VERSION,
)
from commander.document_intelligence.verification import (
    QualityAssessment,
    VerificationOutcome,
    verify_extraction,
)
from commander.errors import DomainError

EXTRACTED_FIELDS = (
    "supplier_name",
    "invoice_number",
    "invoice_date",
    "currency",
    "subtotal",
    "discount",
    "grand_total",
    "cash_tendered",
    "change",
    "final_total_label",
    "evidence_text",
)


def document_event(db, job_id, owner_id, kind: str, payload: dict | None = None):
    db.one(
        "INSERT INTO document_events(job_id,owner_id,kind,payload) VALUES (%s,%s,%s,%s) RETURNING id",
        (job_id, owner_id, kind, db_json(payload or {})),
    )


def _insert_read(
    conn, job_id, owner_id, phase, page_number, crop, result: PatramResult, prompt_version
):
    conn.execute(
        """INSERT INTO document_reads(job_id,owner_id,phase,page_number,crop,adapter_kind,model_id,
           model_revision,prompt_version,raw_response,parsed,parse_error,latency_ms)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
        (
            job_id,
            owner_id,
            phase,
            page_number,
            db_json(crop) if crop is not None else None,
            result.adapter_kind,
            result.model_id,
            result.model_revision,
            prompt_version,
            result.raw_response[:200_000],
            db_json(result.parsed.model_dump(mode="json")) if result.parsed else None,
            result.parse_error,
            result.latency_ms,
        ),
    )


def _insert_extractions(
    conn, job_id, owner_id, extraction: PatramExtraction, parsed: ParsedAmount, page_number
):
    for field in EXTRACTED_FIELDS:
        raw = getattr(extraction, field, None)
        if raw is None or raw == "":
            continue
        normalized = None
        currency = None
        if field == "grand_total" and parsed.value is not None:
            normalized = str(parsed.value)
            currency = parsed.currency
        conn.execute(
            """INSERT INTO document_extractions(job_id,owner_id,field_name,raw_value,normalized_value,
               currency,page_number,bbox,evidence_text) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
            (
                job_id,
                owner_id,
                field,
                str(raw)[:2000],
                normalized,
                currency,
                page_number,
                db_json(extraction.bbox.model_dump()) if extraction.bbox else None,
                extraction.evidence_text[:4000] if extraction.evidence_text else None,
            ),
        )


def _insert_checks(conn, job_id, owner_id, checks: list[VerificationCheck]):
    for check in checks:
        conn.execute(
            """INSERT INTO document_checks(job_id,owner_id,code,status,message,details)
               VALUES (%s,%s,%s,%s,%s,%s) RETURNING id""",
            (job_id, owner_id, check.code, check.status, check.message, db_json(check.details)),
        )


def _duplicate_of(db, owner_id, job_id, extraction: PatramExtraction, parsed: ParsedAmount):
    if parsed.value is None:
        return None
    identity = [
        ("supplier_name", extraction.supplier_name),
        ("invoice_number", extraction.invoice_number),
        ("invoice_date", extraction.invoice_date),
    ]
    clauses = [
        "j.owner_id=%s",
        "j.id<>%s",
        "j.status='succeeded'",
        "e.field_name='grand_total'",
        "e.normalized_value=%s",
    ]
    params: list[Any] = [owner_id, job_id, str(parsed.value)]
    for field, value in identity:
        if not value:
            continue
        clauses.append(
            "EXISTS(SELECT 1 FROM document_extractions x WHERE x.job_id=j.id AND x.owner_id=j.owner_id AND x.field_name=%s AND lower(x.raw_value)=lower(%s))"
        )
        params.extend([field, str(value)[:500]])
    row = db.one(
        "SELECT j.id FROM document_jobs j JOIN document_extractions e ON e.job_id=j.id AND e.owner_id=j.owner_id WHERE "
        + " AND ".join(clauses)
        + " ORDER BY j.created_at DESC LIMIT 1",
        tuple(params),
    )
    return str(row["id"]) if row else None


def _active(db, job_id, lease_token):
    return bool(
        db.one(
            "SELECT 1 FROM document_jobs WHERE id=%s AND status='running' AND lease_token=%s",
            (job_id, lease_token),
        )
    )


def _parse_error_outcome(result: PatramResult, quality: QualityAssessment) -> VerificationOutcome:
    check = VerificationCheck(
        code="MODEL_PARSE_ERROR",
        status="fail",
        message=result.parse_error or "Patram output could not be parsed as the required schema.",
        details={"raw_excerpt": result.raw_response[:500]},
    )
    return VerificationOutcome(
        full=PatramExtraction(found=False, abstain=False, document_type="unknown"),
        focused=None,
        parsed=ParsedAmount(),
        focused_parsed=None,
        currency=None,
        checks=[check],
        quality=quality,
    )


def process_job(db, settings, job: dict, adapter: PatramAdapter) -> dict:
    """Process one claimed document job. Infrastructure failures are not abstentions."""
    started = time.monotonic()
    job_id = job["id"]
    owner_id = job["owner_id"]
    lease_token = job["lease_token"]
    original = db.one(
        "SELECT * FROM document_assets WHERE job_id=%s AND owner_id=%s AND kind='original'",
        (job_id, owner_id),
    )
    if not original:
        raise DomainError("Original document asset is missing", 409, "asset_missing")
    try:
        pages = render_pages(
            bytes(original["data"]),
            original["media_type"],
            settings.document_max_pages,
            settings.document_max_image_pixels,
        )
    except DomainError:
        raise
    if not pages:
        raise DomainError("Document contains no renderable pages", 422, "invalid_file")

    for page in pages:
        digest = hashlib.sha256(page.data).hexdigest()
        db.one(
            """INSERT INTO document_assets(job_id,owner_id,kind,page_number,media_type,sha256,width,height,data)
               VALUES (%s,%s,'page',%s,%s,%s,%s,%s,%s)
               ON CONFLICT(job_id,kind,page_number) DO NOTHING RETURNING id""",
            (
                job_id,
                owner_id,
                page.page_number,
                page.media_type,
                digest,
                page.width,
                page.height,
                page.data,
            ),
        )
    reading = db.one(
        "UPDATE document_jobs SET page_count=%s,stage='reading',adapter_kind=%s,model_id=%s,model_revision=%s,updated_at=now() WHERE id=%s AND lease_token=%s AND status='running' RETURNING id",
        (
            len(pages),
            adapter.adapter_kind,
            adapter.model_id,
            adapter.model_revision,
            job_id,
            lease_token,
        ),
    )
    if not reading:
        return {"status": "cancelled"}
    document_event(db, job_id, owner_id, "stage", {"stage": "reading", "pages": len(pages)})

    full_reads: list[tuple[PageImage, PatramResult]] = []
    for page in pages:
        if not _active(db, job_id, lease_token):
            return {"status": "cancelled"}
        result = adapter.read(page.data, page.media_type, FULL_PROMPT, "full")
        full_reads.append((page, result))

    # If multiple pages contain candidates, keep the first page but force a REVIEW.
    candidate_pages = [
        (page, result)
        for page, result in full_reads
        if result.parsed and result.parsed.grand_total and not result.parsed.abstain
    ]
    multiple_pages = len(candidate_pages) > 1
    selected = candidate_pages[0] if candidate_pages else None

    quality = QualityAssessment()
    focused_result: PatramResult | None = None
    focused_crop_meta: dict | None = None
    if selected:
        page, full_result = selected
        quality = assess_quality(page)
        assert full_result.parsed is not None
        crop_bytes, focused_crop_meta = focused_crop(page, full_result.parsed.bbox)
        if not _active(db, job_id, lease_token):
            return {"status": "cancelled"}
        focused_result = adapter.read(crop_bytes, "image/png", FOCUSED_PROMPT, "focused")
        full_extraction = full_result.parsed
        focused_extraction = focused_result.parsed
        if full_result.parse_error:
            outcome = _parse_error_outcome(full_result, quality)
        elif focused_result.parse_error:
            outcome = verify_extraction(full_extraction, None, quality)
            outcome.checks.append(
                VerificationCheck(
                    code="FOCUSED_PARSE_ERROR",
                    status="warn",
                    message=focused_result.parse_error,
                )
            )
        else:
            outcome = verify_extraction(full_extraction, focused_extraction, quality)
        if multiple_pages:
            outcome.checks.append(
                VerificationCheck(
                    code="MULTIPLE_PAGE_CANDIDATES",
                    status="fail",
                    message="More than one page contains a final-total candidate.",
                )
            )
        duplicate = _duplicate_of(db, owner_id, job_id, full_extraction, outcome.parsed)
        if duplicate:
            outcome.duplicate_of = duplicate
            outcome.checks.append(
                VerificationCheck(
                    code="DUPLICATE_DOCUMENT",
                    status="warn",
                    message="A previously processed document matches this supplier, invoice number, date and total.",
                    details={"duplicate_of": duplicate},
                )
            )
        page_number = page.page_number
    else:
        first_page, first_result = full_reads[0]
        quality = assess_quality(first_page)
        if first_result.parse_error:
            outcome = _parse_error_outcome(first_result, quality)
        else:
            extraction = first_result.parsed or PatramExtraction(
                found=False, abstain=True, document_type="unknown"
            )
            outcome = verify_extraction(extraction, None, quality)
        page_number = first_page.page_number

    decision = decide(outcome)
    # Do not hold a database connection during inference. The conditional
    # update serializes completion with cancellation and lease recovery. If
    # any evidence insert fails, this transaction rolls back the status too.
    elapsed = int((time.monotonic() - started) * 1000)
    with db.connect() as conn:
        updated = conn.execute(
            """UPDATE document_jobs SET status='succeeded',stage='completed',processing_ms=%s,error=NULL,
               duplicate_of=%s,completed_at=now(),updated_at=now(),lease_token=NULL,lease_until=NULL
               WHERE id=%s AND owner_id=%s AND status='running' AND lease_token=%s RETURNING id""",
            (elapsed, outcome.duplicate_of, job_id, owner_id, lease_token),
        ).fetchone()
        if not updated:
            return {"status": "cancelled"}
        for source_page, read in full_reads:
            _insert_read(
                conn, job_id, owner_id, "full", source_page.page_number, None, read, PROMPT_VERSION
            )
        if selected and focused_result:
            _insert_read(
                conn,
                job_id,
                owner_id,
                "focused",
                page_number,
                focused_crop_meta,
                focused_result,
                FOCUSED_PROMPT_VERSION,
            )
            assert selected[1].parsed is not None
            _insert_extractions(
                conn, job_id, owner_id, selected[1].parsed, outcome.parsed, page_number
            )
        _insert_checks(conn, job_id, owner_id, outcome.checks)
        decision_row = conn.execute(
            """INSERT INTO document_decisions(job_id,owner_id,status,field_name,normalized_value,currency,reason,evidence)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
            (
                job_id,
                owner_id,
                decision.status,
                decision.field_name,
                decision.normalized_value,
                decision.currency,
                decision.reason,
                db_json(decision.evidence),
            ),
        ).fetchone()
        conn.execute(
            """INSERT INTO document_events(job_id,owner_id,kind,payload)
               VALUES (%s,%s,'decision',%s)""",
            (
                job_id,
                owner_id,
                db_json({"decision_id": str(decision_row["id"]), "status": decision.status}),
            ),
        )
    return {
        "status": "succeeded",
        "decision": decision.status,
        "page_number": page_number,
    }
