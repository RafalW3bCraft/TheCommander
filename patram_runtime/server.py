"""Private Patram 1.5 GPU runtime.

This service is intentionally separate from the main TheCommander API/worker.
It loads the official BharatGen Patram 1.5 model on an authorized GPU host and
exposes a bounded localhost/private-network `/read` contract. It never accepts
arbitrary URLs, never runs document text as instructions and never stores user
documents.
"""

from __future__ import annotations

import base64
import binascii
import io
import os
import threading
from typing import Any

import torch
from fastapi import FastAPI
from PIL import Image
from pydantic import BaseModel, Field
from transformers import AutoModelForImageTextToText, AutoProcessor

MODEL_ID = os.environ.get("PATRAM_MODEL_ID", "bharatgenai/Patram1.5-7B")
MODEL_REVISION = os.environ.get("PATRAM_MODEL_REVISION", "")
HF_TOKEN = os.environ.get("HF_TOKEN") or None
MAX_NEW_TOKENS = int(os.environ.get("PATRAM_MAX_NEW_TOKENS", "768"))
LOCAL_FILES_ONLY = os.environ.get("PATRAM_LOCAL_FILES_ONLY", "0") == "1"
MAX_IMAGE_BYTES = 12 * 1024 * 1024

app = FastAPI(title="TheCommander Patram Runtime", docs_url=None, redoc_url=None)
_lock = threading.Lock()
_processor: Any = None
_model: Any = None


class ReadRequest(BaseModel):
    model: str = MODEL_ID
    revision: str = MODEL_REVISION
    image_base64: str = Field(max_length=20_000_000)
    media_type: str = "image/png"
    prompt: str = Field(min_length=1, max_length=12_000)
    max_new_tokens: int = Field(default=MAX_NEW_TOKENS, ge=16, le=2048)


def _load() -> tuple[Any, Any]:
    global _processor, _model
    if _model is not None and _processor is not None:
        return _processor, _model
    if not MODEL_REVISION:
        raise RuntimeError("PATRAM_MODEL_REVISION must pin the exact Hugging Face revision")
    if not torch.cuda.is_available():
        raise RuntimeError("Patram 1.5 requires an authorized CUDA GPU")
    _processor = AutoProcessor.from_pretrained(
        MODEL_ID,
        revision=MODEL_REVISION,
        token=HF_TOKEN,
        trust_remote_code=True,
        local_files_only=LOCAL_FILES_ONLY,
    )
    _model = AutoModelForImageTextToText.from_pretrained(
        MODEL_ID,
        revision=MODEL_REVISION,
        token=HF_TOKEN,
        trust_remote_code=True,
        torch_dtype=torch.bfloat16,
        device_map="auto",
        local_files_only=LOCAL_FILES_ONLY,
    )
    _model.eval()
    return _processor, _model


@app.get("/health")
def health():
    return {
        "status": "ready" if torch.cuda.is_available() else "no_gpu",
        "model_id": MODEL_ID,
        "model_revision": MODEL_REVISION,
        "cuda": torch.cuda.is_available(),
        "device": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
    }


@app.post("/read")
def read_document(request: ReadRequest):
    try:
        raw = base64.b64decode(request.image_base64, validate=True)
    except (binascii.Error, ValueError):
        raise RuntimeError("Invalid image_base64") from None
    if not raw or len(raw) > MAX_IMAGE_BYTES:
        raise RuntimeError("Image size is outside the allowed range")
    if request.model != MODEL_ID:
        raise RuntimeError("Served model does not match the requested model")
    if MODEL_REVISION and request.revision and request.revision != MODEL_REVISION:
        raise RuntimeError("Served model revision does not match the requested revision")
    image = Image.open(io.BytesIO(raw)).convert("RGB")
    processor, model = _load()
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "image", "image": image},
                {"type": "text", "text": request.prompt},
            ],
        }
    ]
    with _lock, torch.inference_mode():
        inputs = processor.apply_chat_template(
            messages,
            add_generation_prompt=True,
            tokenize=True,
            return_dict=True,
            return_tensors="pt",
        )
        inputs = {key: value.to(model.device) for key, value in inputs.items()}
        generated = model.generate(
            **inputs,
            max_new_tokens=min(request.max_new_tokens, MAX_NEW_TOKENS),
            do_sample=False,
        )
        input_length = inputs["input_ids"].shape[1]
        text = processor.decode(generated[0][input_length:], skip_special_tokens=True)
    return {
        "text": text,
        "model": MODEL_ID,
        "revision": MODEL_REVISION,
        "device": torch.cuda.get_device_name(0),
    }
