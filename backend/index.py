"""Vercel entry point for the FastAPI application.

Vercel's Python builder loads the top-level ``app`` object from this module when
the project root is ``backend/``. Keeping the entry point at the root (instead
of inside ``api/``) guarantees the ``app`` package is part of the function
bundle, so ``from app.main import app`` always resolves at cold start.

TEMPORARY DIAGNOSTIC: if import fails, return the traceback over HTTP so a
broken deployment can be diagnosed without Vercel dashboard access. Remove this
fallback once the deployment is healthy.
"""

from __future__ import annotations

import traceback

try:
    from app.main import app
except Exception as exc:  # pragma: no cover - deployment diagnostic only
    from fastapi import FastAPI
    from fastapi.responses import JSONResponse

    app = FastAPI()
    _diagnostic = f"{type(exc).__name__}: {exc}\n{traceback.format_exc()}"

    @app.api_route(
        "/{path:path}",
        methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"],
    )
    def import_failure(path: str) -> JSONResponse:
        return JSONResponse(status_code=500, content={"import_error": _diagnostic})

    __all__ = ["app", "_diagnostic"]
else:
    __all__ = ["app"]
