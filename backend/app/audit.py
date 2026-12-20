"""Audit logging for security-relevant actions."""

from __future__ import annotations

from sqlalchemy.orm import Session

from .models import AuditLog


def log_action(
    db: Session,
    action: str,
    user_id: str | None = None,
    resource_id: str | None = None,
    detail: str | None = None,
) -> None:
    """Append an audit entry. Callers commit with their own unit of work."""
    db.add(
        AuditLog(
            user_id=user_id,
            action=action,
            resource_id=resource_id,
            detail=(detail or "")[:2000] or None,
        )
    )
