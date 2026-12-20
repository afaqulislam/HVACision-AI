"""Vercel serverless entry point for the FastAPI application.

Vercel's Python builder imports the ASGI object named ``app`` from this file.
All configuration still comes from environment variables; no secrets are
bundled into the function.
"""

from __future__ import annotations

from app.main import app

__all__ = ["app"]
