"""FastAPI application entry point.

Production behaviour is driven entirely by environment configuration: HTTPS
redirects, trusted hosts, strict CORS, security headers, rate limiting, CSRF
protection, structured access logs and optional Prometheus metrics. The
interactive API docs are disabled outside development/staging.
"""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.httpsredirect import HTTPSRedirectMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from .config import settings
from .database import init_db
from .middleware import (
    CSRFMiddleware,
    RateLimitMiddleware,
    RequestContextMiddleware,
    SecurityHeadersMiddleware,
)
from .routers import assessments, auth, projects, system

logger = logging.getLogger("hvacision.startup")

# Vercel sets VERCEL=1 on every function invocation. Use it to avoid a SQLite
# cold-start write and to allow Vercel hostnames without extra configuration.
ON_VERCEL = bool(os.getenv("VERCEL"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Production schema changes are owned by Alembic. Calling create_all during
    # a serverless cold start would either fail fast or race the migration step.
    # Serverless filesystems are read-only, so never create a local SQLite file
    # there even when ENVIRONMENT was not explicitly set to "production".
    if not settings.is_production and not ON_VERCEL:
        init_db()
    logger.warning(
        "startup environment=%s ai=%s governance=%s job_mode=%s",
        settings.environment,
        "enabled" if settings.ai_available else "deterministic-fallback",
        "approved" if settings.engineering_approved else "pending-sign-off",
        settings.ai_job_mode,
    )
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    description="Explainable preliminary HVAC cooling-load decision support (single room).",
    lifespan=lifespan,
    docs_url="/docs" if settings.docs_enabled else None,
    redoc_url="/redoc" if settings.docs_enabled else None,
    openapi_url="/openapi.json" if settings.docs_enabled else None,
)

# Middleware order: first added is outermost.
# Vercel terminates TLS at the edge; another redirect here can loop.
if settings.https_only and not os.getenv("VERCEL"):
    app.add_middleware(HTTPSRedirectMiddleware)
app.add_middleware(RequestContextMiddleware)
cors_origins = settings.effective_cors_origins
if not cors_origins and settings.is_production:
    logger.error("No CORS_ORIGINS configured; browser clients will be blocked")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-Requested-With", "X-Request-ID"],
)
allowed_hosts = settings.effective_trusted_hosts
if ON_VERCEL and "*.vercel.app" not in allowed_hosts:
    allowed_hosts.append("*.vercel.app")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(CSRFMiddleware)
app.add_middleware(RateLimitMiddleware)

app.include_router(system.router)
app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(assessments.router)


@app.get("/", tags=["system"])
def root() -> dict[str, str]:
    return {
        "name": settings.app_name,
        "version": settings.version,
        "docs": "/docs" if settings.docs_enabled else "disabled",
        "disclaimer": "Preliminary decision support only; not certified HVAC design.",
    }
