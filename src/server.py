from __future__ import annotations

import sys

import structlog
from fastmcp import FastMCP

from src.auth import create_mcp_auth
from src.client import create_upstream_client
from src.config import Settings, get_settings
from src.lifespan import app_lifespan
from src.middleware import setup_middleware

logger = structlog.get_logger(__name__)


def build_route_maps():
    """Build sensible default route maps for OpenAPI-to-MCP conversion.

    - Collection GET endpoints become resources (browsable, cached).
    - Parameterized GET endpoints become resource templates.
    - Mutations (POST, PUT, PATCH, DELETE) become tools.
    """
    try:
        from fastmcp.server.providers.openapi import RouteMap, MCPType  # type: ignore[import-untyped]

        return [
            RouteMap(
                methods=["GET"],
                pattern=r"^/[^/]+$",
                mcp_type=MCPType.RESOURCE,
            ),
            RouteMap(
                methods=["GET"],
                pattern=r".*\{.*\}.*",
                mcp_type=MCPType.RESOURCE_TEMPLATE,
            ),
            RouteMap(
                methods=["POST", "PUT", "PATCH", "DELETE"],
                pattern=r".*",
                mcp_type=MCPType.TOOL,
            ),
        ]
    except ImportError:
        logger.warning("route_map_import_failed_using_defaults")
        return None


def create_server(settings: Settings):
    """Create a production-ready MCP server from an OpenAPI spec."""
    # Load spec
    spec = settings.load_openapi_spec()
    logger.info("openapi_spec_loaded", endpoints=len(spec.get("paths", {})))

    # Create upstream HTTP client
    client = create_upstream_client(settings)
    logger.info(
        "upstream_client_created",
        base_url=settings.upstream_base_url,
        auth_type=settings.upstream_auth_type,
    )

    # Validate base_url is present when spec doesn't have servers
    if not settings.upstream_base_url and not spec.get("servers"):
        logger.warning(
            "no_upstream_base_url",
            message="Neither UPSTREAM_BASE_URL nor spec `servers` is set. "
            "Generated tools will use relative URLs and may fail.",
        )

    # Build the MCP server from the OpenAPI spec
    mcp = FastMCP.from_openapi(
        openapi_spec=spec,
        client=client,
        name=settings.mcp_name,
        route_maps=build_route_maps(),
    )

    # Attach lifespan for clean startup/shutdown
    mcp.lifespan = app_lifespan

    # Attach MCP server auth (HTTP transport only)
    auth = create_mcp_auth(settings)
    if auth is not None:
        mcp.auth = auth

    # Add production middleware
    setup_middleware(mcp, settings)

    return mcp


def configure_logging(settings: Settings) -> None:
    """Configure structlog for the configured format and level."""
    import logging

    import structlog

    level = getattr(logging, settings.log_level.upper(), logging.INFO)

    if settings.log_format == "json":
        structlog.configure(
            processors=[
                structlog.stdlib.filter_by_level,
                structlog.stdlib.add_logger_name,
                structlog.stdlib.add_log_level,
                structlog.stdlib.PositionalArgumentsFormatter(),
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.processors.StackInfoRenderer(),
                structlog.processors.format_exc_info,
                structlog.processors.UnicodeDecoder(),
                structlog.processors.JSONRenderer(),
            ],
            wrapper_class=structlog.stdlib.BoundLogger,
            context_class=dict,
            logger_factory=structlog.stdlib.LoggerFactory(),
            cache_logger_on_first_use=True,
        )
    else:
        structlog.configure(
            processors=[
                structlog.stdlib.filter_by_level,
                structlog.stdlib.add_logger_name,
                structlog.stdlib.add_log_level,
                structlog.stdlib.PositionalArgumentsFormatter(),
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.processors.StackInfoRenderer(),
                structlog.processors.format_exc_info,
                structlog.dev.ConsoleRenderer(),
            ],
            wrapper_class=structlog.stdlib.BoundLogger,
            context_class=dict,
            logger_factory=structlog.stdlib.LoggerFactory(),
            cache_logger_on_first_use=True,
        )

    logging.basicConfig(
        format="%(message)s",
        level=level,
        stream=sys.stderr,
        force=True,
    )
    logger.info("logging_configured", level=settings.log_level, format=settings.log_format)


def main() -> None:
    """Entry point: load settings, create server, and run."""
    settings = get_settings()
    configure_logging(settings)

    logger.info(
        "starting_mcp_server",
        name=settings.mcp_name,
        transport=settings.mcp_transport,
    )

    mcp = create_server(settings)

    if settings.mcp_transport == "http":
        mcp.run(
            transport="http",
            host=settings.mcp_host,
            port=settings.mcp_port,
            show_banner=False,
        )
    else:
        mcp.run(transport="stdio", show_banner=False)
