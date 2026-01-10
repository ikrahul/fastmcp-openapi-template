from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import yaml

# Load the sample spec once for all tests
SAMPLE_SPEC_PATH = Path(__file__).parent.parent / "openapi" / "spec.yaml"


@pytest.fixture(scope="session")
def sample_openapi_spec() -> dict:
    """Load the sample OpenAPI spec as a Python dict."""
    raw = SAMPLE_SPEC_PATH.read_text(encoding="utf-8")
    return yaml.safe_load(raw)


@pytest.fixture
def mock_settings():
    """Return a mock Settings object with test values."""
    from unittest.mock import MagicMock

    settings = MagicMock()
    settings.openapi_spec_path = str(SAMPLE_SPEC_PATH)
    settings.upstream_base_url = "http://localhost:8080/api/v1"
    settings.upstream_auth_type = "none"
    settings.upstream_auth_token = None
    settings.upstream_api_key_header = "X-API-Key"
    settings.upstream_api_key_value = None
    settings.upstream_timeout = 30.0
    settings.mcp_transport = "stdio"
    settings.mcp_host = "127.0.0.1"
    settings.mcp_port = 8000
    settings.mcp_name = "Test MCP Server"
    settings.mcp_instructions = None
    settings.mcp_auth_enabled = False
    settings.mcp_jwt_jwks_uri = None
    settings.mcp_jwt_issuer = None
    settings.mcp_jwt_audience = None
    settings.mask_error_details = True
    settings.log_level = "INFO"
    settings.log_format = "json"
    return settings


@pytest.fixture
def mock_httpx_client():
    """Return a mock httpx AsyncClient."""
    client = AsyncMock()
    client.base_url = "http://localhost:8080/api/v1"
    client.headers = {}
    client.timeout = 30.0
    return client
