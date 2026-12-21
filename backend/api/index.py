"""Legacy Vercel entry point.

The supported entry point is now ``backend/index.py`` at the project root.
This shim is kept for projects whose Vercel Root Directory is ``backend/api``;
it makes the parent ``backend/`` directory importable so the ``app`` package can
still be found. All configuration comes from environment variables.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.main import app  # noqa: E402

__all__ = ["app"]
