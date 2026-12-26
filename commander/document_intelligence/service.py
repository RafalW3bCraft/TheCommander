"""Owner/project-scoped Document Intelligence domain service."""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from uuid import UUID

from commander.db import json as db_json
from commander.document_intelligence.contracts import (
    DocumentDetailView,
    DocumentExportView,
    DocumentJobView,
    DocumentReviewInput,
    DocumentStatusView,
)
from commander.document_intelligence.normalization import normalize_currency, parse_amount
from commander.document_intelligence.preprocessing import (
    SUPPORTED_MEDIA_TYPES,
    detect_media_type,
    sanitize_filename,
)
from commander.errors import DomainError
from commander.projects import require as require_project

JOB_SELECT = """
SELECT j.*, d.status AS decision_status, d.normalized_value AS decision_value,
       d.currency AS decision_currency, d.reason AS decision_reason
FROM document_jobs j
LEFT JOIN LATERAL (
  SELECT * FROM document_decisions WHERE job_id=j.id AND owner_id=j.owner_id
  ORDER BY created_at DESC, id DESC LIMIT 1
) d ON true
"""


def status(db, settings) -> DocumentStatusView:
    row = db.one(
        "SELECT bool_or(seen_at>now()-interval '30 seconds') AS online FROM document_worker_heartbeats"
    )
    return DocumentStatusView(
        enabled=settings.document_intelligence_enabled,
        adapter_kind=settings.document_adapter,
        model_id=settings.patram_model,
        model_revision=settings.patram_model_revision,
        worker_online=bool(row["online"]),
        test_double=settings.document_adapter == "test_double",
        max_upload_bytes=settings.document_max_upload_bytes,
        max_pages=settings.document_max_pages,
        supported_media_types=list(SUPPORTED_MEDIA_TYPES),
    )


def list_jobs(db, owner, project_id: UUID | None = None, status_filter: str | None = None):
    if project_id is not None:
        require_project(db, owner, project_id)
    clauses = ["j.owner_id=%s"]
    params: list = [owner]
    if project_id is not None:
        clauses.append("j.project_id=%s")
        params.append(project_id)
    if status_filter:
        if status_filter not in ("queued", "running", "succeeded", "failed", "cancelled"):
            raise DomainError("Unsupported document status filter", 422)
        clauses.append("j.status=%s")
        params.append(status_filter)
    rows = db.all(
        JOB_SELECT
        + " WHERE "
        + " AND ".join(clauses)
        + " ORDER BY j.created_at DESC, j.id DESC LIMIT 100",
        tuple(params),
    )
    return [DocumentJobView.model_validate(dict(row)) for row in rows]


def _job(db, owner, job_id):
    row = db.one(JOB_SELECT + " WHERE j.id=%s AND j.owner_id=%s", (job_id, owner))
    if not row:
        raise DomainError("Document not found", 404)
    return row


def detail(db, owner, job_id) -> DocumentDetailView:
    job = _job(db, owner, job_id)
    return DocumentDetailView(
        **DocumentJobView.model_validate(dict(job)).model_dump(),
        assets=db.all(
            "SELECT id,kind,page_number,media_type,width,height,sha256 FROM document_assets WHERE job_id=%s AND owner_id=%s ORDER BY kind DESC,page_number",
            (job_id, owner),
        ),
        reads=db.all(
            "SELECT * FROM document_reads WHERE job_id=%s AND owner_id=%s ORDER BY created_at,id",
            (job_id, owner),
        ),
        extractions=db.all(
            "SELECT * FROM document_extractions WHERE job_id=%s AND owner_id=%s ORDER BY created_at,id",
            (job_id, owner),
        ),
        checks=db.all(
            "SELECT * FROM document_checks WHERE job_id=%s AND owner_id=%s ORDER BY created_at,id",
            (job_id, owner),
        ),
        decisions=db.all(
            "SELECT * FROM document_decisions WHERE job_id=%s AND owner_id=%s ORDER BY created_at,id",
            (job_id, owner),
        ),
        reviews=db.all(
            "SELECT * FROM document_reviews WHERE job_id=%s AND owner_id=%s ORDER BY created_at,id",
            (job_id, owner),
        ),
        events=db.all(
            "SELECT * FROM document_events WHERE job_id=%s AND owner_id=%s ORDER BY id",
            (job_id, owner),
        ),
    )


def create_job(
    db, settings, owner, project_id: UUID, filename: str, data: bytes, content_type: str
):
    project = require_project(db, owner, project_id)
    if not data:
        raise DomainError("The uploaded document is empty", 422, "invalid_file")
    if len(data) > settings.document_max_upload_bytes:
        raise DomainError("The uploaded document exceeds the size limit", 413, "file_too_large")
    media_type = detect_media_type(data)
    if media_type not in SUPPORTED_MEDIA_TYPES:
        raise DomainError("Upload a PNG, JPEG or PDF document", 422, "invalid_file")
    declared = (content_type or "").split(";")[0].strip().lower()
    if declared and declared not in SUPPORTED_MEDIA_TYPES:
        raise DomainError("The declared media type is not supported", 422, "invalid_file")
    safe_name = sanitize_filename(filename)
    digest = hashlib.sha256(data).hexdigest()
    with db.connect() as conn:
        job = conn.execute(
            """INSERT INTO document_jobs(owner_id,project_id,original_filename,media_type,size_bytes,sha256,adapter_kind,model_id,model_revision)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
            (
                owner,
                project["id"],
                safe_name,
                media_type,
                len(data),
                digest,
                settings.document_adapter,
                settings.patram_model,
                settings.patram_model_revision,
            ),
        ).fetchone()
        conn.execute(
            """INSERT INTO document_assets(job_id,owner_id,kind,page_number,media_type,sha256,data)
               VALUES (%s,%s,'original',0,%s,%s,%s)""",
            (job["id"], owner, media_type, digest, data),
        )
        conn.execute(
            "INSERT INTO document_events(job_id,owner_id,kind,payload) VALUES (%s,%s,'queued',%s)",
            (job["id"], owner, db_json({"filename": safe_name, "bytes": len(data)})),
        )
    return DocumentJobView.model_validate(dict(job))


def cancel(db, owner, job_id) -> DocumentDetailView:
    with db.connect() as conn:
        row = conn.execute(
            """UPDATE document_jobs SET status='cancelled',error='Cancelled by owner',lease_token=NULL,
               lease_until=NULL,updated_at=now(),completed_at=now()
               WHERE id=%s AND owner_id=%s AND status IN ('queued','running') RETURNING id""",
            (job_id, owner),
        ).fetchone()
        if not row:
            existing = conn.execute(
                "SELECT status FROM document_jobs WHERE id=%s AND owner_id=%s", (job_id, owner)
            ).fetchone()
            if not existing:
                raise DomainError("Document not found", 404)
            raise DomainError("Document is already complete or cancelled", 409)
        conn.execute(
            "INSERT INTO document_events(job_id,owner_id,kind) VALUES (%s,%s,'cancelled')",
            (job_id, owner),
        )
    return detail(db, owner, job_id)


def review(db, owner, job_id, data: DocumentReviewInput) -> DocumentDetailView:
    with db.connect() as conn:
        job = conn.execute(
            "SELECT * FROM document_jobs WHERE id=%s AND owner_id=%s FOR UPDATE", (job_id, owner)
        ).fetchone()
        if not job:
            raise DomainError("Document not found", 404)
        if job["status"] != "succeeded":
            raise DomainError("Only completed documents can be reviewed", 409)
        decision = conn.execute(
            "SELECT * FROM document_decisions WHERE id=%s AND job_id=%s AND owner_id=%s",
            (data.decision_id, job_id, owner),
        ).fetchone()
        if not decision:
            raise DomainError("Decision changed; reload before reviewing", 409, "conflict")
        if conn.execute(
            "SELECT 1 FROM document_reviews WHERE decision_id=%s AND owner_id=%s",
            (data.decision_id, owner),
        ).fetchone():
            raise DomainError("This decision has already been reviewed", 409, "conflict")
        corrected = None
        corrected_currency = None
        if data.action == "correct":
            parsed = parse_amount(
                data.corrected_value,
                default_currency=data.corrected_currency or decision["currency"],
            )
            if parsed.value is None or parsed.ambiguous:
                raise DomainError("Use an unambiguous amount, for example 1250.00", 422)
            if data.corrected_currency and (
                not normalize_currency(data.corrected_currency)
                or normalize_currency(data.corrected_currency)
                != normalize_currency(parsed.currency)
            ):
                raise DomainError("Enter a supported currency matching the amount", 422)
            corrected = str(parsed.value)
            corrected_currency = normalize_currency(data.corrected_currency) or parsed.currency
        conn.execute(
            """INSERT INTO document_reviews(job_id,owner_id,decision_id,action,corrected_value,corrected_currency,note)
               VALUES (%s,%s,%s,%s,%s,%s,%s)""",
            (
                job_id,
                owner,
                data.decision_id,
                data.action,
                corrected,
                corrected_currency,
                data.note.strip(),
            ),
        )
        conn.execute(
            "UPDATE document_jobs SET human_corrected=%s,updated_at=now() WHERE id=%s AND owner_id=%s",
            (data.action in ("correct", "reject"), job_id, owner),
        )
        conn.execute(
            "INSERT INTO document_events(job_id,owner_id,kind,payload) VALUES (%s,%s,'human_review',%s)",
            (
                job_id,
                owner,
                db_json(
                    {
                        "decision_id": str(data.decision_id),
                        "action": data.action,
                        "corrected_value": corrected,
                        "corrected_currency": corrected_currency,
                    }
                ),
            ),
        )
    return detail(db, owner, job_id)


def asset(db, owner, job_id, kind: str, page_number: int = 0):
    row = _job(db, owner, job_id)
    if kind == "original":
        asset_row = db.one(
            "SELECT media_type,data,sha256 FROM document_assets WHERE job_id=%s AND owner_id=%s AND kind='original'",
            (job_id, owner),
        )
    else:
        asset_row = db.one(
            "SELECT media_type,data,sha256 FROM document_assets WHERE job_id=%s AND owner_id=%s AND kind='page' AND page_number=%s",
            (job_id, owner, page_number),
        )
    if not asset_row:
        raise DomainError("Document page not found", 404)
    return asset_row, row


def export_bundle(db, owner, job_id) -> DocumentExportView:
    return DocumentExportView(
        exported_at=datetime.now(timezone.utc),
        document=detail(db, owner, job_id),
        disclaimer=(
            "Automatic decisions are model-assisted and may be wrong. Human corrections are stored separately from model accuracy."
        ),
    )
