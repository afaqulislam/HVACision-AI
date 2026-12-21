"""Vercel entry point for the FastAPI application.

Vercel's Python builder loads the top-level ``app`` object from this module when
the project root is ``backend/``. Keeping the entry point at the root (instead
of inside ``api/``) guarantees the ``app`` package is part of the function
bundle, so ``from app.main import app`` always resolves at cold start.
"""

from __future__ import annotations

from app.main import app

__all__ = ["app"]
