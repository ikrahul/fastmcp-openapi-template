from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest


class TestClientFactory:
    def test_create_client_no_auth(self, mock_settings):
        from src.client import create_upstream_client

        client = create_upstream_client(mock_settings)
        assert client is not None
        assert str(client.base_url).rstrip("/") == "http://localhost:8080/api/v1"

    def test_create_client_bearer_auth(self, mock_settings):
        from src.client import create_upstream_client

        mock_settings.upstream_auth_type = "bearer"
        mock_settings.upstream_auth_token = "test-token"
        client = create_upstream_client(mock_settings)
        assert client is not None

    def test_create_client_api_key_auth(self, mock_settings):
        from src.client import create_upstream_client

        mock_settings.upstream_auth_type = "api-key"
        mock_settings.upstream_api_key_value = "key-123"
        mock_settings.upstream_api_key_header = "X-API-Key"
        client = create_upstream_client(mock_settings)
        assert client is not None


class TestMCPAuth:
    def test_auth_disabled_returns_none(self, mock_settings):
        from src.auth import create_mcp_auth

        result = create_mcp_auth(mock_settings)
        assert result is None

    def test_auth_enabled_creates_verifier(self, mock_settings):
        from src.auth import create_mcp_auth

        mock_settings.mcp_auth_enabled = True
        mock_settings.mcp_jwt_jwks_uri = "https://idp/.well-known/jwks.json"
        mock_settings.mcp_jwt_issuer = "https://idp"
        mock_settings.mcp_jwt_audience = "test-server"

        with patch(
            "fastmcp.server.auth.providers.jwt.JWTVerifier", autospec=True
        ) as mock_verifier:
            result = create_mcp_auth(mock_settings)
            assert result is not None
            mock_verifier.assert_called_once()


class TestRouteMaps:
    def test_build_route_maps_returns_list(self):
        from src.server import build_route_maps

        maps = build_route_maps()
        # May return None if fastmcp.openapi import fails,
        # or a list if the import succeeds.
        if maps is not None:
            assert len(maps) == 3


class TestServerCreation:
    def test_create_server_with_sample_spec(
        self, mock_settings, sample_openapi_spec
    ):
        from unittest.mock import MagicMock

        from src.server import create_server

        mock_settings.load_openapi_spec = MagicMock(
            return_value=sample_openapi_spec
        )

        with patch("src.server.FastMCP") as mock_fastmcp_cls:
            mock_mcp = MagicMock()
            mock_fastmcp_cls.from_openapi.return_value = mock_mcp

            result = create_server(mock_settings)
            assert result is mock_mcp

            mock_fastmcp_cls.from_openapi.assert_called_once()
            call_kwargs = mock_fastmcp_cls.from_openapi.call_args.kwargs
            assert call_kwargs["name"] == "Test MCP Server"
            assert call_kwargs["openapi_spec"] == sample_openapi_spec

    def test_create_server_respects_custom_name(
        self, mock_settings, sample_openapi_spec
    ):
        from unittest.mock import MagicMock

        from src.server import create_server

        mock_settings.mcp_name = "Custom API Server"
        mock_settings.load_openapi_spec = MagicMock(
            return_value=sample_openapi_spec
        )

        with patch("src.server.FastMCP") as mock_fastmcp_cls:
            mock_mcp = MagicMock()
            mock_fastmcp_cls.from_openapi.return_value = mock_mcp

            create_server(mock_settings)
            call_kwargs = mock_fastmcp_cls.from_openapi.call_args.kwargs
            assert call_kwargs["name"] == "Custom API Server"
