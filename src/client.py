from __future__ import annotations

import httpx

from src.config import Settings


def create_upstream_client(settings: Settings) -> httpx.AsyncClient:
    """Build an httpx AsyncClient configured for the upstream API.

    Handles Bearer token and API-key authentication modes based on settings.
    """
    headers: dict[str, str] = {}
    default_headers: dict[str, str] = {}

    if settings.upstream_auth_type == "bearer" and settings.upstream_auth_token:
        default_headers["Authorization"] = f"Bearer {settings.upstream_auth_token}"
    elif settings.upstream_auth_type == "api-key" and settings.upstream_api_key_value:
        default_headers[settings.upstream_api_key_header] = (
            settings.upstream_api_key_value
        )

    kwargs: dict = {
        "headers": {**default_headers, **headers},
        "timeout": httpx.Timeout(settings.upstream_timeout),
    }
    if settings.upstream_base_url.strip():
        kwargs["base_url"] = settings.upstream_base_url.strip()

    return httpx.AsyncClient(**kwargs)
