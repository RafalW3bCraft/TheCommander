"""Typed contracts for document processing, verification and human review."""

from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from commander.contracts import Strict

DocumentType = Literal[
    "supplier_bill",
    "invoice",
    "receipt",
    "credit_note",
    "quote",
    "purchase_order",
    "other",
    "unknown",
]
DecisionStatus = Literal["ACCEPT", "REVIEW", "ABSTAIN"]
CheckStatus = Literal["pass", "fail", "warn", "not_applicable"]
JobStatus = Literal["queued", "running", "succeeded", "failed", "cancelled"]


class BoundingBox(Strict):
    x0: float = Field(ge=0, le=1)
    y0: float = Field(ge=0, le=1)
    x1: float = Field(gt=0, le=1)
    y1: float = Field(gt=0, le=1)

    @field_validator("x1")
    @classmethod
    def x1_after_x0(cls, value, info):
        if value <= info.data.get("x0", 0):
            raise ValueError("x1 must be greater than x0")
        return value

    @field_validator("y1")
    @classmethod
    def y1_after_y0(cls, value, info):
        if value <= info.data.get("y0", 0):
            raise ValueError("y1 must be greater than y0")
        return value


class TaxLine(Strict):
    label: str = ""
    rate: str | None = None
    amount: str | None = None


class LineItem(Strict):
    description: str = ""
    quantity: str | None = None
    unit_price: str | None = None
    line_total: str | None = None


class PatramExtraction(BaseModel):
    """Model output. Extra keys are ignored but the raw response is preserved."""

    model_config = ConfigDict(extra="ignore")

    found: bool = False
    abstain: bool = False
    document_type: DocumentType = "unknown"
    supplier_name: str | None = None
    invoice_number: str | None = None
    invoice_date: str | None = None
    currency: str | None = None
    line_items: list[LineItem] = Field(default_factory=list)
    subtotal: str | None = None
    discount: str | None = None
    taxes: list[TaxLine] = Field(default_factory=list)
    additional_charges: str | None = None
    round_off: str | None = None
    grand_total: str | None = None
    cash_tendered: str | None = None
    change: str | None = None
    payment_info: str | None = None
    final_total_label: str | None = None
    evidence_text: str | None = None
    bbox: BoundingBox | None = None
    notes: str | None = None


class ParsedAmount(Strict):
    raw: str | None = None
    value: Decimal | None = None
    minor_units: int | None = None
    currency: str | None = None
    ambiguous: bool = False
    reason: str | None = None


class VerificationCheck(Strict):
    code: str
    status: CheckStatus
    message: str
    details: dict = Field(default_factory=dict)


class DecisionResult(Strict):
    status: DecisionStatus
    field_name: str = "grand_total"
    normalized_value: str | None = None
    currency: str | None = None
    reason: str
    evidence: dict = Field(default_factory=dict)


class DocumentStatusView(Strict):
    enabled: bool
    adapter_kind: str
    model_id: str
    model_revision: str
    worker_online: bool
    test_double: bool
    max_upload_bytes: int
    max_pages: int
    supported_media_types: list[str]


class DocumentJobView(BaseModel):
    id: UUID
    project_id: UUID
    original_filename: str
    media_type: str
    size_bytes: int
    sha256: str
    status: JobStatus
    stage: str
    adapter_kind: str
    model_id: str
    model_revision: str
    prompt_version: str
    page_count: int
    processing_ms: int | None
    error: str | None
    human_corrected: bool
    duplicate_of: UUID | None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None
    decision_status: DecisionStatus | None = None
    decision_value: str | None = None
    decision_currency: str | None = None
    decision_reason: str | None = None


class DocumentAssetView(BaseModel):
    id: UUID
    kind: str
    page_number: int
    media_type: str
    width: int | None
    height: int | None
    sha256: str


class DocumentReadView(BaseModel):
    id: UUID
    phase: str
    page_number: int
    crop: dict | None
    adapter_kind: str
    model_id: str
    model_revision: str
    prompt_version: str
    raw_response: str
    parsed: dict | None
    parse_error: str | None
    latency_ms: int
    created_at: datetime


class DocumentExtractionView(BaseModel):
    id: UUID
    field_name: str
    raw_value: str | None
    normalized_value: str | None
    currency: str | None
    page_number: int | None
    bbox: dict | None
    evidence_text: str | None
    created_at: datetime


class DocumentCheckView(BaseModel):
    id: UUID
    code: str
    status: str
    message: str
    details: dict
    created_at: datetime


class DocumentDecisionView(BaseModel):
    id: UUID
    status: DecisionStatus
    field_name: str
    normalized_value: str | None
    currency: str | None
    reason: str
    evidence: dict
    created_at: datetime


class DocumentReviewView(BaseModel):
    id: UUID
    decision_id: UUID
    action: str
    corrected_value: str | None
    corrected_currency: str | None
    note: str
    created_at: datetime


class DocumentEventView(BaseModel):
    id: int
    kind: str
    payload: dict
    created_at: datetime


class DocumentDetailView(DocumentJobView):
    assets: list[DocumentAssetView]
    reads: list[DocumentReadView]
    extractions: list[DocumentExtractionView]
    checks: list[DocumentCheckView]
    decisions: list[DocumentDecisionView]
    reviews: list[DocumentReviewView]
    events: list[DocumentEventView]


class DocumentReviewInput(Strict):
    decision_id: UUID
    action: Literal["accept", "correct", "reject"]
    corrected_value: str | None = Field(default=None, max_length=200)
    corrected_currency: str | None = Field(default=None, max_length=12)
    note: str = Field(default="", max_length=2000)

    @model_validator(mode="after")
    def correction_required(self):
        if self.action == "correct" and not self.corrected_value:
            raise ValueError("Corrected value is required")
        if self.action != "correct" and self.corrected_value:
            raise ValueError("Corrected value is only allowed for correction")
        return self


class DocumentExportView(Strict):
    exported_at: datetime
    document: DocumentDetailView
    disclaimer: str
