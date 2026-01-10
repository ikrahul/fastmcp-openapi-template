#!/usr/bin/env bash
set -euo pipefail

# ── FastMCP OpenAPI MCP Server — Dev Launcher ────────────────
# Usage: ./scripts/dev.sh [--http]

TRANSPORT="${1:-stdio}"

cd "$(dirname "$0")/.."

if [ ! -f .env ]; then
    echo "No .env found. Copying .env.example -> .env"
    cp .env.example .env
    echo "Edit .env with your settings, then re-run."
    exit 1
fi

if [ "$TRANSPORT" = "--http" ]; then
    export MCP_TRANSPORT=http
    echo "Starting in HTTP mode on http://${MCP_HOST:-127.0.0.1}:${MCP_PORT:-8000}"
else
    echo "Starting in STDIO mode (for MCP clients like Claude Code)"
fi

uv run python -m src
