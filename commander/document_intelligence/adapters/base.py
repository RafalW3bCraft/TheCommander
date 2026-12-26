"""Adapter contract and strict JSON parsing for Patram outputs."""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass
from typing import Protocol

from commander.document_intelligence.contracts import PatramExtraction


@dataclass
class PatramResult:
    raw_response: str
    parsed: PatramExtraction | None
    parse_error: str | None
    adapter_kind: str
    model_id: str
    model_revision: str
    latency_ms: int

    @property
    def needs_focused_read(self) -> bool:
        return bool(self.parsed and self.parsed.grand_total and not self.parsed.abstain)


class PatramAdapter(Protocol):
    adapter_kind: str
    model_id: str
    model_revision: str

    def read(self, image: bytes, media_type: str, prompt: str, phase: str) -> PatramResult: ...


def parse_patram_json(raw: str) -> tuple[PatramExtraction | None, str | None]:
    text = (raw or "").strip()
    if not text:
        return None, "Model returned an empty response"
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end < start:
        return None, "Model response did not contain a JSON object"
    try:
        payload = json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None, "Model response was not valid JSON"
    if not isinstance(payload, dict):
        return None, "Model response JSON was not an object"
    try:
        return PatramExtraction.model_validate(payload), None
    except Exception:
        return None, "Model response did not match the extraction schema"


def result_from_raw(
    raw: str,
    *,
    adapter_kind: str,
    model_id: str,
    model_revision: str,
    started: float | None = None,
) -> PatramResult:
    parsed, error = parse_patram_json(raw)
    latency = int((time.monotonic() - started) * 1000) if started is not None else 0
    return PatramResult(
        raw_response=raw,
        parsed=parsed,
        parse_error=error,
        adapter_kind=adapter_kind,
        model_id=model_id,
        model_revision=model_revision,
        latency_ms=latency,
    )
