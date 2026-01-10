from __future__ import annotations

from typing import Any

import structlog

from src.config import Settings

logger = structlog.get_logger(__name__)


def create_mcp_auth(settings: Settings) -> Any | None:
    """Create the MCP server auth provider based on settings.

    Returns a JWTVerifier when auth is enabled (HTTP transport only),
    or None when auth is disabled (stdio / open HTTP).
    """
    if not settings.mcp_auth_enabled:
        logger.info("MCP server auth disabled")
        return None

    from fastmcp.server.auth.providers.jwt import JWTVerifier

    logger.info(
        "MCP server auth enabled",
        issuer=settings.mcp_jwt_issuer,
        audience=settings.mcp_jwt_audience,
    )

    return JWTVerifier(
        jwks_uri=settings.mcp_jwt_jwks_uri,  # type: ignore[arg-type]
        issuer=settings.mcp_jwt_issuer,  # type: ignore[arg-type]
        audience=settings.mcp_jwt_audience,  # type: ignore[arg-type]
    )
