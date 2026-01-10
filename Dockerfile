# ── Build stage ──────────────────────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /app

RUN --mount=from=ghcr.io/astral-sh/uv:latest,source=/uv,target=/usr/local/bin/uv \
    uv venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY pyproject.toml ./
RUN uv pip install --no-cache -r /dev/stdin <<'DEPS'
fastmcp>=3.0.0,<4.0.0
httpx>=0.27.0
pydantic-settings>=2.0.0
python-dotenv>=1.0.0
pyyaml>=6.0
structlog>=24.0.0
DEPS

# ── Runtime stage ────────────────────────────────────────────
FROM python:3.12-slim AS runtime

RUN groupadd -r app && useradd -r -g app -d /app app

COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

WORKDIR /app
COPY src/ ./src/
COPY openapi/ ./openapi/

USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD python -c "import httpx; httpx.get('http://localhost:8000/health').raise_for_status()" || exit 1

ENTRYPOINT ["python", "-m", "src"]
