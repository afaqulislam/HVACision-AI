"""Verify the configured database connection.

Run from the backend directory after setting DATABASE_URL in backend/.env:

    python -m scripts.check_db

Credentials are never printed. A successful run prints the host/database and
the server version, then tells you whether migrations have been applied.
"""

from __future__ import annotations

import sys

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.config import settings
from app.database import engine


def _safe_target(url: str) -> str:
    """Strip user/password and query parameters before displaying a URL."""
    target = url.split("://", 1)[-1]
    if "@" in target:
        target = target.rsplit("@", 1)[-1]
    return target.split("?", 1)[0]


def main() -> int:
    print(f"Target: {_safe_target(settings.database_url)}")
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            if settings.database_url.startswith("postgresql"):
                version = connection.execute(text("SELECT version()")).scalar_one()
                print(f"Connected. Server: {version}")
            else:
                print("Connected. Server: SQLite")
            has_version_table = connection.execute(
                text(
                    "SELECT 1 FROM information_schema.tables "
                    "WHERE table_name = 'alembic_version'"
                )
                if settings.database_url.startswith("postgresql")
                else text(
                    "SELECT 1 FROM sqlite_master WHERE type = 'table' "
                    "AND name = 'alembic_version'"
                )
            ).first()
    except SQLAlchemyError as exc:
        print(f"Connection failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    if has_version_table:
        print("Migrations: version table present. Run 'python -m alembic upgrade head' to be sure.")
    else:
        print("Migrations: NOT applied. Run 'python -m alembic upgrade head' before starting the API.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
