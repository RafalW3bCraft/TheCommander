"""Private HTTP adapter for Patram 1.5 via vLLM or the Transformers runtime."""

from __future__ import annotations

import base64
import json
import time

import httpx

from commander.document_intelligence.adapters.base import PatramResult, result_from_raw
from commander.errors import DomainError


class PatramHTTPAdapter:
    def __init__(
        self,
        *,
        mode: str,
        base_url: str,
        model: str,
        revision: str,
        api_key: str = "",
        timeout: float = 180.0,
        transport: httpx.BaseTransport | None = None,
    ):
        if mode not in ("patram_vllm", "patram_transformers"):
            raise ValueError("Unsupported Patram adapter mode")
        self.adapter_kind = mode
        self.base_url = base_url.rstrip("/")
        self.model_id = model
        self.model_revision = revision
        self.api_key = api_key
        self.timeout = timeout
        self.transport = transport

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def read(self, image: bytes, media_type: str, prompt: str, phase: str) -> PatramResult:
        encoded = base64.b64encode(image).decode("ascii")
        if self.adapter_kind == "patram_vllm":
            url = self.base_url + "/chat/completions"
            body = {
                "model": self.model_id,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image_url",
                                "image_url": {"url": f"data:{media_type};base64,{encoded}"},
                            },
                            {"type": "text", "text": prompt},
                        ],
                    }
                ],
                "max_tokens": 768,
                "temperature": 0,
                "response_format": {"type": "json_object"},
            }
        else:
            url = self.base_url + "/read"
            body = {
                "model": self.model_id,
                "revision": self.model_revision,
                "image_base64": encoded,
                "media_type": media_type,
                "prompt": prompt,
                "max_new_tokens": 768,
            }
        started = time.monotonic()
        try:
            with httpx.Client(
                timeout=self.timeout,
                follow_redirects=False,
                trust_env=False,
                transport=self.transport,
            ) as client:
                response = client.post(url, headers=self._headers(), json=body)
                if response.status_code != 200:
                    raise DomainError("Patram runtime returned an error", 503, "patram_unavailable")
                if len(response.content) > 2_000_000:
                    raise DomainError(
                        "Patram runtime response exceeded the size limit",
                        502,
                        "patram_malformed",
                    )
                data = response.json()
        except DomainError:
            raise
        except (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError):
            raise DomainError(
                "Patram runtime did not return a usable response", 503, "patram_unavailable"
            ) from None
        except (ValueError, json.JSONDecodeError):
            raise DomainError(
                "Patram runtime returned malformed JSON", 502, "patram_malformed"
            ) from None
        # The private /read contract must attest both fields. Standard vLLM
        # responses can omit revision, so independently verify its deployment.
        private = self.adapter_kind == "patram_transformers"
        if isinstance(data, dict) and (
            data.get("model", None if private else self.model_id) != self.model_id
            or data.get("revision", None if private else self.model_revision) != self.model_revision
        ):
            raise DomainError("Unexpected Patram model or revision", 502, "patram_malformed")
        if self.adapter_kind == "patram_vllm":
            try:
                raw = data["choices"][0]["message"]["content"]
                if not isinstance(raw, str):
                    raise ValueError()
            except (KeyError, IndexError, TypeError, ValueError):
                raise DomainError(
                    "Patram runtime returned an invalid completion", 502, "patram_malformed"
                ) from None
        else:
            raw = data.get("text") if isinstance(data, dict) else None
            if not isinstance(raw, str):
                raise DomainError(
                    "Patram runtime returned an invalid read", 502, "patram_malformed"
                ) from None
        return result_from_raw(
            raw,
            adapter_kind=self.adapter_kind,
            model_id=self.model_id,
            model_revision=self.model_revision,
            started=started,
        )
