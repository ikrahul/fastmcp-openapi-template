from __future__ import annotations

import structlog
from fastmcp.server.middleware.error_handling import ErrorHandlingMiddleware
from fastmcp.server.middleware.logging import StructuredLoggingMiddleware

from src.config import Settings

logger = structlog.get_logger(__name__)


def setup_middleware(mcp, settings: Settings) -> None:
    """Add production middleware to an MCP server.

    Order matters: ErrorHandling wraps outermost so it catches
    exceptions from all downstream middleware and handlers.
    StructuredLogging goes last in the ingress chain (first
    to see the response on egress).
    """
    mcp.add_middleware(
        ErrorHandlingMiddleware(
            include_traceback=not settings.mask_error_details,
            transform_errors=True,
        )
    )
    logger.info("middleware_added", name="ErrorHandlingMiddleware")

    mcp.add_middleware(
        StructuredLoggingMiddleware(
            include_payloads=settings.log_level == "DEBUG",
            include_payload_length=True,
        )
    )
    logger.info("middleware_added", name="StructuredLoggingMiddleware")
