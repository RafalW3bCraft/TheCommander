"""Gated real Patram 1.5 inference check. Never runs in ordinary offline CI."""

import os
from pathlib import Path

import pytest

from commander.document_intelligence.adapters.patram_http import PatramHTTPAdapter
from commander.document_intelligence.prompts import FULL_PROMPT


@pytest.mark.skipif(
    os.environ.get("RUN_PATRAM_GPU") != "1", reason="authorized GPU check not requested"
)
def test_real_patram_reads_synthetic_bill():
    base_url = os.environ.get("PATRAM_BASE_URL", "")
    revision = os.environ.get("PATRAM_MODEL_REVISION", "")
    mode = os.environ.get("PATRAM_LIVE_MODE", "patram_transformers")
    if not base_url or not revision:
        pytest.fail("PATRAM_BASE_URL and PATRAM_MODEL_REVISION are required for the live GPU check")
    image = Path("hackathons/bharatgen/examples/clean_bill.png").read_bytes()
    adapter = PatramHTTPAdapter(
        mode=mode,
        base_url=base_url,
        model=os.environ.get("PATRAM_MODEL", "bharatgenai/Patram1.5-7B"),
        revision=revision,
        api_key=os.environ.get("PATRAM_API_KEY", ""),
    )
    result = adapter.read(image, "image/png", FULL_PROMPT, "full")
    assert result.adapter_kind != "test_double"
    assert result.model_revision == revision
    assert result.raw_response.strip()
    assert result.parsed is not None, result.parse_error
    assert result.parsed.grand_total is not None
