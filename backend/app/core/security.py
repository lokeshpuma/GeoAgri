"""
Security helpers (PRD v4.0 P2-1, P2-2):
- Supabase JWT verification helper (via Supabase Auth endpoint when configured)
- Safe source error code sanitizer (never leaks internal stack/URLs to clients)
- Simple sliding-window in-memory rate limiter middleware
"""
from __future__ import annotations

import logging
import time
from collections import defaultdict, deque
from typing import Optional

import httpx
from fastapi import Header, HTTPException, Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def sanitize_source_error(source_name: str, exc: Exception | str) -> str:
    """Logs detailed error server-side and returns a safe public code (PRD v4.0 P2-2)."""
    logger.warning("Upstream source failure [%s]: %s", source_name, exc)
    msg = str(exc).lower()
    if "credentials" in msg or "unconfigured" in msg or "key file" in msg or "gee-key" in msg or "missing" in msg:
        return "SOURCE_UNCONFIGURED"
    if "timeout" in msg or "timed out" in msg:
        return "SOURCE_TIMEOUT"
    if "synthetic" in msg:
        return "SOURCE_UNAVAILABLE"
    return "SOURCE_FETCH_FAILED"


async def verify_supabase_user(
    authorization: Optional[str] = Header(default=None),
) -> Optional[dict]:
    """
    Verifies a Supabase Bearer JWT if SUPABASE_URL & SUPABASE_ANON_KEY are configured.
    Returns user dict or None if auth is unconfigured / anonymous request.
    Raises 401 when a Bearer token is supplied and invalid.
    """
    if not authorization:
        return None
    if not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Invalid Authorization header format.")

    token = authorization.split(" ", 1)[1].strip()
    settings = get_settings()
    if not settings.SUPABASE_URL or not (settings.SUPABASE_ANON_KEY or settings.SUPABASE_SERVICE_ROLE_KEY):
        raise HTTPException(status_code=503, detail="Authentication service is not configured.")

    api_key = settings.SUPABASE_ANON_KEY or settings.SUPABASE_SERVICE_ROLE_KEY
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.get(
            f"{settings.SUPABASE_URL.rstrip('/')}/auth/v1/user",
            headers={"Authorization": f"Bearer {token}", "apikey": api_key},
        )
    if resp.status_code != 200:
        raise HTTPException(status_code=401, detail="Invalid or expired session token.")
    return resp.json()


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Lightweight sliding-window per-client rate limiter (PRD v4.0 P2-1)."""

    def __init__(self, app, max_requests_per_minute: int = 120):
        super().__init__(app)
        self.max_rpm = max_requests_per_minute
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next):
        if request.url.path in ("/", "/api/v1/health", "/api/v1/health/sources"):
            return await call_next(request)
        now = time.monotonic()
        client_id = request.client.host if request.client else "unknown"
        q = self._hits[client_id]
        cutoff = now - 60.0
        while q and q[0] < cutoff:
            q.popleft()
        if len(q) >= self.max_rpm:
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Please retry shortly."},
            )
        q.append(now)
        return await call_next(request)
