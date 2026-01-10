from __future__ import annotations

import os
from unittest.mock import patch

import pytest
from pydantic import ValidationError

from src.config import Settings


class TestSettingsDefaults:
    def test_default_values(self):
        with patch.dict(os.environ, {}, clear=True):
            settings = Settings()
            assert settings.openapi_spec_path == "openapi/spec.yaml"
            assert settings.upstream_auth_type == "none"
            assert settings.mcp_transport == "stdio"
            assert settings.mcp_port == 8000
            assert settings.mask_error_details is True
            assert settings.log_format == "json"

    def test_env_override(self):
        env = {
            "OPENAPI_SPEC_PATH": "/custom/spec.json",
            "UPSTREAM_BASE_URL": "https://api.prod.example.com",
            "UPSTREAM_AUTH_TYPE": "bearer",
            "UPSTREAM_AUTH_TOKEN": "tok123",
            "MCP_TRANSPORT": "http",
            "MCP_PORT": "9000",
            "MASK_ERROR_DETAILS": "false",
            "LOG_LEVEL": "DEBUG",
            "LOG_FORMAT": "text",
        }
        with patch.dict(os.environ, env, clear=True):
            settings = Settings()
            assert settings.openapi_spec_path == "/custom/spec.json"
            assert settings.upstream_base_url == "https://api.prod.example.com"
            assert settings.upstream_auth_type == "bearer"
            assert settings.upstream_auth_token == "tok123"
            assert settings.mcp_transport == "http"
            assert settings.mcp_port == 9000
            assert settings.mask_error_details is False
            assert settings.log_level == "DEBUG"
            assert settings.log_format == "text"


class TestAuthValidation:
    def test_bearer_auth_requires_token(self):
        env = {
            "UPSTREAM_AUTH_TYPE": "bearer",
            "UPSTREAM_BASE_URL": "https://api.example.com",
        }
        with patch.dict(os.environ, env, clear=True):
            with pytest.raises(ValidationError):
                Settings()

    def test_api_key_auth_requires_value(self):
        env = {
            "UPSTREAM_AUTH_TYPE": "api-key",
            "UPSTREAM_BASE_URL": "https://api.example.com",
        }
        with patch.dict(os.environ, env, clear=True):
            with pytest.raises(ValidationError):
                Settings()

    def test_bearer_auth_with_token_succeeds(self):
        env = {
            "UPSTREAM_AUTH_TYPE": "bearer",
            "UPSTREAM_AUTH_TOKEN": "valid-token",
            "UPSTREAM_BASE_URL": "https://api.example.com",
        }
        with patch.dict(os.environ, env, clear=True):
            settings = Settings()
            assert settings.upstream_auth_token == "valid-token"

    def test_mcp_auth_requires_jwt_fields(self):
        env = {
            "MCP_AUTH_ENABLED": "true",
            "UPSTREAM_BASE_URL": "https://api.example.com",
        }
        with patch.dict(os.environ, env, clear=True):
            with pytest.raises(ValidationError):
                Settings()

    def test_mcp_auth_with_all_fields_succeeds(self):
        env = {
            "MCP_AUTH_ENABLED": "true",
            "MCP_JWT_JWKS_URI": "https://idp/.well-known/jwks.json",
            "MCP_JWT_ISSUER": "https://idp",
            "MCP_JWT_AUDIENCE": "my-server",
            "UPSTREAM_BASE_URL": "https://api.example.com",
        }
        with patch.dict(os.environ, env, clear=True):
            settings = Settings()
            assert settings.mcp_jwt_issuer == "https://idp"


class TestOpenAPISpecLoading:
    def test_load_local_spec(self, sample_openapi_spec):
        settings = Settings(openapi_spec_path=str(
            __import__("pathlib").Path(__file__).parent.parent / "openapi" / "spec.yaml"
        ))
        spec = settings.load_openapi_spec()
        assert "openapi" in spec
        assert "paths" in spec
        assert "/pets" in spec["paths"]

    def test_file_not_found_raises(self):
        settings = Settings(openapi_spec_path="/nonexistent/spec.yaml")
        with pytest.raises(FileNotFoundError):
            settings.load_openapi_spec()
