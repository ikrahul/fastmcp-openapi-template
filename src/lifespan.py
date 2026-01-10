from __future__ import annotations

import structlog
from fastmcp.server.lifespan import lifespan

logger = structlog.get_logger(__name__)


@lifespan
async def app_lifespan(server):
    """Application lifespan: validate spec on startup, cleanup on shutdown.

    The OpenAPI spec and upstream client are created before the server
    is built (via FastMCP.from_openapi). This lifespan handles any
    additional startup validation and shutdown cleanup.

    Add custom startup logic (e.g., warming caches, checking upstream
    health) before the yield. Add cleanup (e.g., closing connections,
    flushing metrics) in the finally block.
    """
    logger.info("server_starting")
    try:
        yield {}
    finally:
        logger.info("server_shutdown_complete")
