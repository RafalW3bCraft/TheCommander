"""Authenticated Document Intelligence API routes."""

from __future__ import annotations

from uuid import UUID

from fastapi import Depends, File, Form, Query, Response, UploadFile

from commander import document_intelligence as di
from commander.document_intelligence.contracts import (
    DocumentDetailView,
    DocumentExportView,
    DocumentJobView,
    DocumentReviewInput,
    DocumentStatusView,
)
from commander.errors import DomainError


def install(app, db, settings, principal):
    @app.get("/api/documents/status", response_model=DocumentStatusView)
    def document_status(owner=Depends(principal)):
        return di.service.status(db, settings)

    @app.get("/api/documents", response_model=list[DocumentJobView])
    def list_documents(
        project_id: UUID | None = None,
        status: str | None = Query(default=None),
        owner=Depends(principal),
    ):
        return di.service.list_jobs(db, owner, project_id, status)

    @app.post("/api/documents", response_model=DocumentJobView)
    async def upload_document(
        project_id: UUID = Form(...),
        file: UploadFile = File(...),
        owner=Depends(principal),
    ):
        if not settings.document_intelligence_enabled:
            raise DomainError("Document Intelligence is disabled", 503, "disabled")
        maximum = settings.document_max_upload_bytes
        data = bytearray()
        try:
            while True:
                chunk = await file.read(64 * 1024)
                if not chunk:
                    break
                data.extend(chunk)
                if len(data) > maximum:
                    raise DomainError(
                        "The uploaded document exceeds the size limit", 413, "file_too_large"
                    )
        finally:
            await file.close()
        return di.service.create_job(
            db,
            settings,
            owner,
            project_id,
            file.filename or "document",
            bytes(data),
            file.content_type or "",
        )

    @app.get("/api/documents/{job_id}", response_model=DocumentDetailView)
    def get_document(job_id: UUID, owner=Depends(principal)):
        return di.service.detail(db, owner, job_id)

    @app.get("/api/documents/{job_id}/pages/{page_number}")
    def get_document_page(job_id: UUID, page_number: int, owner=Depends(principal)):
        if page_number < 1:
            raise DomainError("Page number must be positive", 422)
        row, _ = di.service.asset(db, owner, job_id, "page", page_number)
        return Response(
            content=bytes(row["data"]),
            media_type=row["media_type"],
            headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
        )

    @app.get("/api/documents/{job_id}/original")
    def get_document_original(job_id: UUID, owner=Depends(principal)):
        row, job = di.service.asset(db, owner, job_id, "original")
        safe = job["original_filename"].replace('"', "")
        return Response(
            content=bytes(row["data"]),
            media_type=row["media_type"],
            headers={
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "Content-Disposition": f'attachment; filename="{safe}"',
            },
        )

    @app.get("/api/documents/{job_id}/export", response_model=DocumentExportView)
    def export_document(job_id: UUID, owner=Depends(principal)):
        return di.service.export_bundle(db, owner, job_id)

    @app.post("/api/documents/{job_id}/cancel", response_model=DocumentDetailView)
    def cancel_document(job_id: UUID, owner=Depends(principal)):
        return di.service.cancel(db, owner, job_id)

    @app.post("/api/documents/{job_id}/review", response_model=DocumentDetailView)
    def review_document(job_id: UUID, data: DocumentReviewInput, owner=Depends(principal)):
        return di.service.review(db, owner, job_id, data)
