"""HTTP middleware: per-client rate limiting and security headers."""
from __future__ import annotations

import threading
import time
from collections import defaultdict, deque

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from .config import settings

# Route groups and their per-client limits (requests per window). Auth is strict to blunt
# credential stuffing; the ML-backed endpoints are bounded so one client can't saturate them.
_GROUPS: list[tuple[str, tuple[str, ...]]] = [
    ("auth", ("/api/auth/login", "/api/auth/signup")),
    ("compute", ("/api/chat/ai", "/api/nlu/analyze")),
]


def _group_for(path: str, method: str) -> str | None:
    if method != "POST":
        return None
    for name, prefixes in _GROUPS:
        if any(path == p for p in prefixes):
            return name
    return None


class RateLimiter:
    """Sliding-window limiter keyed by (group, client IP). In-process: one bucket per
    worker. For multiple instances back this with Redis (see README roadmap)."""

    def __init__(self):
        self._hits: dict[tuple[str, str], deque] = defaultdict(deque)
        self._lock = threading.Lock()
        self._last_sweep: float | None = None

    def limit_for(self, group: str) -> int:
        return settings.auth_rate_limit if group == "auth" else settings.api_rate_limit

    def allow(self, group: str, client: str, now: float | None = None) -> tuple[bool, int]:
        """Returns (allowed, retry_after_seconds)."""
        now = time.monotonic() if now is None else now
        window = settings.auth_rate_window_sec
        with self._lock:
            q = self._hits[(group, client)]
            while q and q[0] <= now - window:
                q.popleft()
            if len(q) >= self.limit_for(group):
                return False, max(1, int(q[0] + window - now) + 1)
            q.append(now)
            if self._last_sweep is None:
                self._last_sweep = now
            elif now - self._last_sweep > window:  # drop idle clients so memory stays bounded
                for key in [k for k, v in self._hits.items() if not v or v[-1] <= now - window]:
                    del self._hits[key]
                self._last_sweep = now
        return True, 0

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


limiter = RateLimiter()


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        group = _group_for(request.url.path, request.method)
        if group:
            # Behind a proxy (Render/Vercel), uvicorn's --proxy-headers sets client.host
            # from X-Forwarded-For, so this is the real client, not the proxy.
            client = request.client.host if request.client else "unknown"
            ok, retry_after = limiter.allow(group, client)
            if not ok:
                return JSONResponse(status_code=429, headers={"Retry-After": str(retry_after)},
                                    content={"detail": "Too many requests, please slow down."})
        return await call_next(request)


SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Cross-Origin-Opener-Policy": "same-origin",
}
# The API serves JSON only; the interactive docs page (development) needs its CDN assets.
API_CSP = "default-src 'none'; frame-ancestors 'none'"


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        for k, v in SECURITY_HEADERS.items():
            response.headers.setdefault(k, v)
        if not request.url.path.startswith(("/docs", "/redoc", "/openapi.json")):
            response.headers.setdefault("Content-Security-Policy", API_CSP)
        if settings.is_production:
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        # Personal financial conversations must not be cached by browsers or proxies.
        if request.url.path.startswith(("/api/chat", "/api/profile", "/api/auth/me")):
            response.headers.setdefault("Cache-Control", "no-store")
        return response
