"""Health, readiness, metrics, AI status and reference-data endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..ai import LLMClient
from ..config import settings
from ..database import get_db
from ..engine import constants as C

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/health")
def health() -> dict[str, object]:
    """Liveness probe. Never touches the database or external services."""
    return {
        "status": "ok",
        "version": settings.version,
        "app": settings.app_name,
        "environment": settings.environment,
    }


@router.get("/readyz")
def readiness(db: Session = Depends(get_db)) -> dict[str, object]:
    """Readiness probe: checks the database connection used by every request."""
    try:
        db.execute(text("SELECT 1"))
        database = "ok"
    except Exception as exc:
        database = f"unavailable: {type(exc).__name__}"
    ai = "ok" if settings.ai_available else "degraded (deterministic fallback active)"
    auth = "ok" if settings.auth_secret_configured else "misconfigured (SECRET_KEY missing/too short)"
    ready = database == "ok" and settings.auth_secret_configured
    return {
        "ready": ready,
        "database": database,
        "ai": ai,
        "auth": auth,
        "engineering_governance": "approved" if settings.engineering_approved else "pending sign-off",
    }


@router.get("/metrics", include_in_schema=False)
def metrics() -> Response:
    from ..metrics import CONTENT_TYPE_LATEST, generate_latest

    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@router.get("/ai/status")
def ai_status() -> dict[str, object]:
    return LLMClient().status()


@router.get("/system/config")
def public_config() -> dict[str, object]:
    """Non-secret runtime facts the browser needs, including publication state."""
    return {
        "environment": settings.environment,
        "version": settings.version,
        "units": "SI",
        "allow_signup": settings.allow_signup,
        "guest_access": settings.allow_guest,
        "auth_configured": settings.auth_secret_configured,
        "engineering_approval": {
            "approved": settings.engineering_approved,
            "reviewer": settings.engineering_reviewer,
            "approved_on": settings.engineering_approval_date,
            "reference_version": settings.reference_source_version,
        },
        "method_id": C.METHOD_IDS["aggregation"],
        "reference_version": C.REFERENCE_VERSION,
    }


def _options(mapping: dict[str, dict]) -> list[dict[str, object]]:
    return [
        {"value": key, "label": value["label"], "source": value.get("source")}
        for key, value in mapping.items()
    ]


@router.get("/reference/options")
def reference_options() -> dict[str, object]:
    """Reference selections and defaults for the input form.

    All values are labelled so the UI can show whether a value is sourced or
    a demonstration assumption.
    """
    return {
        "building_types": [
            {"value": value, "label": value.replace("_", " ").title()} for value in C.BUILDING_TYPES
        ],
        "orientations": [{"value": value, "label": value} for value in C.ORIENTATIONS],
        "wall_types": _options(C.WALL_TYPES),
        "roof_types": _options(C.ROOF_TYPES),
        "glazing_types": _options(C.GLAZING_TYPES),
        "shading_types": _options(C.SHADING_TYPES),
        "karachi_design_conditions": C.KARACHI_DESIGN_CONDITIONS,
        "source_labels": sorted(C.VALID_SOURCES),
        "nominal_capacity_tr_steps": list(C.NOMINAL_CAPACITY_TR_STEPS),
        "sizing_margin_pct": C.SIZING_SAFETY_MARGIN * 100,
        "oversizing_margin_pct": C.OVERSIZING_MARGIN * 100,
        "units": "SI",
        "method": {
            "id": C.METHOD_IDS["aggregation"],
            "limits": list(C.METHOD_LIMITS),
            "approval": "approved" if settings.engineering_approved else "pending sign-off",
            "reference_version": C.REFERENCE_VERSION,
        },
        "references": C.REFERENCE_SOURCES,
    }
