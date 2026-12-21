"""Cross-cutting HTTP middleware for production deployments.

- Request IDs and structured JSON access logs.
- Security headers (HSTS, CSP, clickjacking/MIME/Referrer hardening).
- Per-client rate limiting (in-process, or Redis when REDIS_URL is configured).
- Cookie CSRF protection via the double-submit-style custom header requirement.

All behaviour is configurable through ``app.config.settings`` so local tests
and development keep working without extra infrastructure.
"""

from __future__ import annotations

import json
import logging
import sys
import threading
import time
import uuid
from collections import defaultdict, deque
from typing import Any

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from .config import settings

logger = logging.getLogger("hvacision.access")
if not logger.handlers:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
logger.setLevel(logging.INFO)

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
EXEMPT_PATHS = {"/api/health", "/api/readyz", "/api/auth/login", "/api/auth/register"}


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Attach a request ID, log the outcome and emit a timing metric."""

    async def dispatch(self, request: Request, call_next: Any) -> Response:
        request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
        request.state.request_id = request_id
        started = time.perf_counter()
        status_code = 500
        response: Response | None = None
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        finally:
            duration_ms = (time.perf_counter() - started) * 1000
            if response is not None:
                response.headers["X-Request-ID"] = request_id
            if settings.request_log_json:
                logger.info(
                    json.dumps(
                        {
                            "event": "request",
                            "request_id": request_id,
                            "method": request.method,
                            "path": request.url.path,
                            "status": status_code,
                            "duration_ms": round(duration_ms, 2),
                            "client": _client_ip(request),
                        }
                    )
                )
            try:
                from .metrics import REQUEST_LATENCY, REQUESTS_TOTAL

                REQUESTS_TOTAL.labels(request.method, request.url.path, str(status_code)).inc()
                REQUEST_LATENCY.labels(request.method, request.url.path).observe(duration_ms / 1000)
            except Exception:  # metrics must never break a request
                pass


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Apply conservative security headers to every response."""

    async def dispatch(self, request: Request, call_next: Any) -> Response:
        response = await call_next(request)
        headers = {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "strict-origin-when-cross-origin",
            "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
            "Content-Security-Policy": (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline'; "
                "style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data: blob:; "
                "font-src 'self' data:; "
                "connect-src 'self' https:; "
                "frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
            ),
        }
        if settings.https_only:
            headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        for key, value in headers.items():
            response.headers[key] = value
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Sliding-window rate limit keyed by client IP.

    Uses Redis when configured so the limit is shared across workers/instances;
    otherwise an in-process window is used (single instance only).
    """

    def __init__(self, app: Any) -> None:
        super().__init__(app)
        self._windows: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()
        self._limit = settings.rate_limit_per_minute

    @staticmethod
    def _now() -> float:
        return time.time()

    def _redis_allow(self, key: str) -> bool:
        from .queue import client

        redis = client()
        count = int(redis.incr(key))
        if count == 1:
            redis.expire(key, 60)
        return count <= self._limit

    def _local_allow(self, key: str, now: float) -> bool:
        with self._lock:
            window = self._windows[key]
            while window and now - window[0] >= 60:
                window.popleft()
            if len(window) >= self._limit:
                return False
            window.append(now)
            return True

    async def dispatch(self, request: Request, call_next: Any) -> Response:
        if (
            request.url.path in EXEMPT_PATHS
            or request.method == "OPTIONS"
            or self._limit <= 0
        ):
            return await call_next(request)
        key = f"hvacision:ratelimit:{_client_ip(request)}"
        now = self._now()
        allowed = False
        if settings.redis_url:
            try:
                allowed = self._redis_allow(key)
            except Exception:  # fail open, do not block legitimate users
                allowed = self._local_allow(key, now)
        else:
            allowed = self._local_allow(key, now)
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests. Please retry in a minute."},
                headers={"Retry-After": "60"},
            )
        return await call_next(request)


class CSRFMiddleware(BaseHTTPMiddleware):
    """Require a custom header on cookie-authenticated state-changing requests.

    SameSite cookies reduce risk, but production uses SameSite=None for
    cross-domain deployments. This header requirement plus Origin allowlisting
    protects cookie-authenticated browser requests.
    """

    async def dispatch(self, request: Request, call_next: Any) -> Response:
        if request.method not in SAFE_METHODS and request.cookies.get("hv_access"):
            has_bearer = bool(request.headers.get("authorization"))
            has_xrw = bool(request.headers.get("x-requested-with"))
            if not has_bearer and not has_xrw:
                return JSONResponse(
                    status_code=403,
                    content={"detail": "Missing CSRF header (X-Requested-With)."},
                )

            # For cookie-authenticated browser writes, enforce Origin/Referer when present.
            if not has_bearer:
                origin = request.headers.get("origin")
                referer = request.headers.get("referer")
                source = origin or referer
                if source:
                    from urllib.parse import urlparse

                    parsed = urlparse(source)
                    source_origin = f"{parsed.scheme}://{parsed.netloc}".rstrip("/")
                    allowed = {o.rstrip("/") for o in settings.cors_origin_list}
                    host_origin = f"{request.url.scheme}://{request.url.netloc}".rstrip("/")
                    if source_origin not in allowed and source_origin != host_origin:
                        return JSONResponse(
                            status_code=403,
                            content={"detail": "Origin not allowed."},
                        )
        return await call_next(request)
