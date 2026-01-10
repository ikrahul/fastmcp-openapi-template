from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

import structlog
import yaml
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = structlog.get_logger(__name__)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── OpenAPI spec ────────────────────────────────────────────
    openapi_spec_path: str = "openapi/spec.yaml"

    # ── Upstream API ────────────────────────────────────────────
    upstream_base_url: str = ""
    upstream_auth_type: Literal["bearer", "api-key", "none"] = "none"
    upstream_auth_token: str | None = None
    upstream_api_key_header: str = "X-API-Key"
    upstream_api_key_value: str | None = None
    upstream_timeout: float = 30.0

    # ── MCP transport ───────────────────────────────────────────
    mcp_transport: Literal["stdio", "http"] = "stdio"
    mcp_host: str = "127.0.0.1"
    mcp_port: int = 8000

    # ── MCP server identity ─────────────────────────────────────
    mcp_name: str = "OpenAPI MCP Server"
    mcp_instructions: str | None = None

    # ── MCP server auth (HTTP transport only) ───────────────────
    mcp_auth_enabled: bool = False
    mcp_jwt_jwks_uri: str | None = None
    mcp_jwt_issuer: str | None = None
    mcp_jwt_audience: str | None = None

    # ── Error handling ──────────────────────────────────────────
    mask_error_details: bool = True

    # ── Logging ─────────────────────────────────────────────────
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    log_format: Literal["json", "text"] = "json"

    @model_validator(mode="after")
    def _validate_auth_requirements(self) -> Settings:
        if self.mcp_auth_enabled:
            missing = []
            if not self.mcp_jwt_jwks_uri:
                missing.append("MCP_JWT_JWKS_URI")
            if not self.mcp_jwt_issuer:
                missing.append("MCP_JWT_ISSUER")
            if not self.mcp_jwt_audience:
                missing.append("MCP_JWT_AUDIENCE")
            if missing:
                raise ValueError(
                    f"MCP_AUTH_ENABLED is true but required fields are missing: "
                    f"{', '.join(missing)}"
                )
        return self

    @model_validator(mode="after")
    def _validate_upstream_auth(self) -> Settings:
        if self.upstream_auth_type != "none" and not self.upstream_base_url.strip():
            raise ValueError(
                "UPSTREAM_BASE_URL is required when UPSTREAM_AUTH_TYPE "
                f"is '{self.upstream_auth_type}'"
            )
        if self.upstream_auth_type == "bearer" and not self.upstream_auth_token:
            raise ValueError(
                "UPSTREAM_AUTH_TYPE is 'bearer' but UPSTREAM_AUTH_TOKEN is not set"
            )
        if self.upstream_auth_type == "api-key" and not self.upstream_api_key_value:
            raise ValueError(
                "UPSTREAM_AUTH_TYPE is 'api-key' but UPSTREAM_API_KEY_VALUE is not set"
            )
        return self

    def load_openapi_spec(self) -> dict:
        """Load the OpenAPI spec from a file path or URL.

        Supports JSON (.json) and YAML (.yaml, .yml) files.
        Uses httpx for URL-based specs.
        """
        path = self.openapi_spec_path

        if path.startswith(("http://", "https://")):
            import httpx

            logger.info("Fetching OpenAPI spec from URL", url=path)
            response = httpx.get(path, timeout=self.upstream_timeout)
            response.raise_for_status()
            content_type = response.headers.get("content-type", "")
            if "yaml" in content_type or path.endswith((".yaml", ".yml")):
                return yaml.safe_load(response.text)
            return response.json()

        spec_file = Path(path)
        if not spec_file.exists():
            raise FileNotFoundError(f"OpenAPI spec not found: {spec_file.absolute()}")

        logger.info("Loading OpenAPI spec from file", path=str(spec_file))
        raw = spec_file.read_text(encoding="utf-8")

        if spec_file.suffix in (".yaml", ".yml"):
            return yaml.safe_load(raw)

        return json.loads(raw)


def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
