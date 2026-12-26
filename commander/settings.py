import re
from pathlib import Path
from typing import Literal

from cryptography.fernet import Fernet
from pydantic import AliasChoices, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", ".env.runtime"), extra="ignore", hide_input_in_errors=True
    )
    database_url: str
    database_schema: str = Field(default="commander", pattern=r"^[a-z][a-z0-9_]{0,62}$")
    encryption_key: str
    bootstrap_token: str = Field(min_length=32)
    app_origin: str = "http://localhost:8000"
    production: bool = False
    workspace_root: Path = Path(".runtime/notes")
    nebius_api_key: str = ""
    nebius_base_url: str = "https://api.tokenfactory.nebius.com/v1"
    nebius_model: str = Field(
        default="nvidia/nemotron-3-super-120b-a12b",
        validation_alias=AliasChoices("NEBIUS_MODEL", "MODEL_ID", "nebius_model"),
    )
    inference_provider: Literal["nebius", "openai", "anthropic", "vultr"] = "nebius"
    provider_model: str = Field(default="", max_length=200, pattern=r"^[A-Za-z0-9_.:/-]*$")
    vultr_api_key: str = ""
    sandbox_enabled: bool = False
    sandbox_code_image: str = "docker.io/library/python:3.13-slim-bookworm@sha256:4cea12ab7d78a3312c85f8cab19b6971d4fe9704da25443986c0bc20a6678850"
    sandbox_proxy_image: str = "localhost/commander-egress:1"
    sandbox_browser_image: str = "localhost/commander-browser:1.64.1"
    sandbox_model: str = Field(default="", max_length=200, pattern=r"^[A-Za-z0-9_.:/-]*$")
    sandbox_vision_model: str = Field(default="", max_length=200, pattern=r"^[A-Za-z0-9_.:/-]*$")
    sandbox_browser_domains: list[str] = Field(default_factory=list, max_length=20)
    sandbox_browser_fixture_origin: str = ""
    sandbox_retention_days: int = Field(default=7, ge=1, le=30)
    sandbox_timeout_seconds: int = Field(default=45, ge=5, le=120)
    sandbox_runtime: str = Field(default="runsc", pattern=r"^[a-z][a-z0-9_-]{0,30}$")
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    memory_index_url: str = ""
    memory_index_token: str = ""
    document_intelligence_enabled: bool = False
    document_adapter: Literal["disabled", "patram_vllm", "patram_transformers", "test_double"] = (
        "disabled"
    )
    patram_base_url: str = ""
    patram_api_key: str = ""
    patram_model: str = "bharatgenai/Patram1.5-7B"
    patram_model_revision: str = ""
    document_max_upload_bytes: int = Field(default=10_000_000, ge=1024, le=10_000_000)
    document_max_pages: int = Field(default=5, ge=1, le=10)
    document_max_image_pixels: int = Field(default=25_000_000, ge=100_000, le=100_000_000)
    document_processing_timeout_seconds: int = Field(default=180, ge=30, le=600)
    database_notes: bool = False
    github_token: str = ""
    github_repository: str = ""
    tavily_api_key: str = ""
    max_steps: int = Field(default=5, ge=1, le=10)
    max_output_tokens: int = Field(default=2048, ge=128, le=8192)
    max_context_chars: int = Field(default=32000, ge=4000, le=100000)
    max_run_seconds: int = Field(default=180, ge=30, le=600)
    max_daily_runs: int = Field(default=50, ge=1, le=5000)
    max_daily_tokens: int = Field(default=100000, ge=1000)
    api_rate_limit_per_minute: int = Field(default=300, ge=10, le=10000)
    daily_spend_limit_usd: float | None = Field(default=None, gt=0)
    input_usd_per_million: float | None = Field(default=None, ge=0)
    output_usd_per_million: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_runtime(self):
        Fernet(self.encryption_key.encode())
        if self.sandbox_browser_fixture_origin:
            from urllib.parse import urlsplit

            from commander.sandbox.contracts import safe_url

            origin = self.sandbox_browser_fixture_origin
            safe_url(origin, self.sandbox_browser_domains)
            parsed = urlsplit(origin)
            if parsed.path or parsed.query or parsed.fragment or parsed.port is not None:
                raise ValueError("Browser fixture must use an exact HTTPS origin without a path")
        if self.memory_index_url:
            from commander.memory_index import MemoryIndex

            MemoryIndex(self.memory_index_url, self.memory_index_token)
        elif self.memory_index_token:
            raise ValueError("Memory index token requires an explicit index URL")
        if self.document_intelligence_enabled:
            if self.document_adapter == "disabled":
                raise ValueError("Document Intelligence requires an explicit adapter")
            if self.document_adapter == "test_double" and self.production:
                raise ValueError("The document test double is forbidden in production")
            if self.document_adapter in ("patram_vllm", "patram_transformers"):
                from urllib.parse import urlsplit

                endpoint = urlsplit(self.patram_base_url)
                if (
                    endpoint.scheme not in ("http", "https")
                    or not endpoint.hostname
                    or endpoint.username
                    or endpoint.password
                    or endpoint.query
                    or endpoint.fragment
                ):
                    raise ValueError(
                        "PATRAM_BASE_URL must be an HTTP(S) endpoint without credentials"
                    )
                if endpoint.scheme == "http" and endpoint.hostname not in (
                    "127.0.0.1",
                    "localhost",
                    "::1",
                ):
                    raise ValueError("Plain HTTP Patram endpoints are limited to loopback")
                if not re.fullmatch(r"[0-9a-f]{40}", self.patram_model_revision):
                    raise ValueError("PATRAM_MODEL_REVISION must pin a 40-character commit SHA")
        if self.production:
            from urllib.parse import urlsplit

            parsed_origin = urlsplit(self.app_origin)
            if (
                parsed_origin.scheme != "https"
                or not parsed_origin.hostname
                or parsed_origin.username
                or parsed_origin.password
                or parsed_origin.path
                or parsed_origin.query
                or parsed_origin.fragment
                or self.app_origin != f"https://{parsed_origin.netloc}"
            ):
                raise ValueError("Production APP_ORIGIN must be an exact HTTPS origin")
        if self.nebius_base_url.rstrip("/") not in {
            "https://api.tokenfactory.nebius.com/v1",
            "https://api.tokenfactory.us-central1.nebius.com/v1",
        }:
            raise ValueError("Only documented Nebius endpoints are allowed")
        if not self.nebius_model.startswith("nvidia/"):
            raise ValueError("NEBIUS_MODEL must select an NVIDIA model")
        if self.inference_provider != "nebius" and not self.provider_model:
            raise ValueError("Optional inference providers require an explicit model")
        return self


def inference_model(settings):
    return (
        settings.nebius_model
        if settings.inference_provider == "nebius"
        else settings.provider_model
    )


def inference_endpoint(settings):
    endpoints = {
        "vultr": "https://api.vultrinference.com/v1",
        "openai": "https://api.openai.com/v1",
        "anthropic": "https://api.anthropic.com/v1",
    }
    return (
        settings.nebius_base_url
        if settings.inference_provider == "nebius"
        else endpoints[settings.inference_provider]
    )
