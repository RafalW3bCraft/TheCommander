"""Clearly labelled scripted test double. It performs no OCR and reads no pixels."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from commander.document_intelligence.adapters.base import PatramResult, result_from_raw


class TestDoubleAdapter:
    __test__ = False
    adapter_kind = "test_double"
    model_id = "fixture-patram-test-double"
    model_revision = "test-double"

    def __init__(
        self,
        responses: dict[tuple[str, str], dict[str, Any] | str] | None = None,
        *,
        default_full: dict[str, Any] | None = None,
        default_focused: dict[str, Any] | None = None,
    ):
        self.responses = responses or {}
        self.default_full = default_full
        self.default_focused = default_focused

    def read(self, image: bytes, media_type: str, prompt: str, phase: str) -> PatramResult:
        digest = hashlib.sha256(image).hexdigest()
        response = self.responses.get((digest, phase))
        if response is None:
            response = self.responses.get(("*", phase))
        if response is None:
            response = self.default_full if phase == "full" else self.default_focused
        if response is None:
            response = {
                "found": False,
                "abstain": True,
                "document_type": "unknown",
                "notes": "No scripted test-double response for this image hash.",
            }
        raw = response if isinstance(response, str) else json.dumps(response)
        return result_from_raw(
            raw,
            adapter_kind=self.adapter_kind,
            model_id=self.model_id,
            model_revision=self.model_revision,
        )
