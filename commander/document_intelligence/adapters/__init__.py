"""Adapter factory. Production never silently substitutes the test double."""

from commander.document_intelligence.adapters.base import PatramAdapter, PatramResult
from commander.document_intelligence.adapters.patram_http import PatramHTTPAdapter
from commander.document_intelligence.adapters.test_double import TestDoubleAdapter
from commander.errors import DomainError


def build_adapter(settings, transport=None) -> PatramAdapter:
    if not settings.document_intelligence_enabled:
        raise DomainError("Document Intelligence is disabled", 503, "disabled")
    kind = settings.document_adapter
    if kind == "test_double":
        if settings.production:
            raise DomainError(
                "The document test double is forbidden in production", 503, "disabled"
            )
        return TestDoubleAdapter()
    if kind in ("patram_vllm", "patram_transformers"):
        return PatramHTTPAdapter(
            mode=kind,
            base_url=settings.patram_base_url,
            model=settings.patram_model,
            revision=settings.patram_model_revision,
            api_key=settings.patram_api_key,
            timeout=float(settings.document_processing_timeout_seconds),
            transport=transport,
        )
    raise DomainError("Document Intelligence adapter is not configured", 503, "disabled")


__all__ = ["PatramAdapter", "PatramResult", "TestDoubleAdapter", "build_adapter"]
