"""API-key access control for write and outreach endpoints (spec 7.4/7.5).

When DASHBOARD_API_KEY is set, mutating endpoints require a matching X-API-Key
header. The dashboard sends it from its server-side proxy route, so the key
never ships in the browser bundle. When unset, the app stays open for local
development and demo runs. Read endpoints and the Retell webhook (which has its
own shared secret) are unaffected.
"""
from fastapi import Header, HTTPException, status

from app.core.config import settings


def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    if settings.dashboard_api_key and x_api_key != settings.dashboard_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
        )
