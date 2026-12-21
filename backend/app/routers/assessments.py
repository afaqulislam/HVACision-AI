"""Validation, calculation, AI, history, export and report endpoints.

Every resource is checked against the signed-in user before data is returned.
"""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from ..ai import run_validation_agent
from ..auth import current_user
from ..config import settings
from ..database import get_db
from ..engine import generate_report_pdf, validate_input
from ..models import User
from ..schemas import AssessmentInput, QuestionRequest
from ..services import assessment as service

router = APIRouter(prefix="/api/assessments", tags=["assessments"])


def _not_found(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


@router.post("/validate")
def validate(
    payload: AssessmentInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Check completeness and ranges without calculating (PRD FR-02)."""
    data = payload.to_payload()
    if payload.project_id:
        project = service.get_project(db, payload.project_id, user.id)
        if project is None:
            raise _not_found("Project not found")
        for field in ("project_name", "building_type", "location"):
            if not data.get(field):
                data[field] = getattr(project, field)
    result = validate_input(data)
    return {"valid": result.valid, "validation": run_validation_agent(result)}


@router.post("", status_code=status.HTTP_201_CREATED)
def create(
    payload: AssessmentInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    try:
        result = service.create_assessment(
            db, payload.to_payload(), payload.project_id, user.id, payload.use_ai
        )
    except service.NotFoundError as exc:
        raise _not_found(str(exc))
    if not result["valid"]:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=result)
    return result["record"]


@router.get("/history")
def history(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    """A flat, reverse-chronological list of the user's assessments."""
    from ..models import Calculation, Project, Room

    base = (
        db.query(Calculation)
        .join(Room, Calculation.room_id == Room.id)
        .join(Project, Room.project_id == Project.id)
        .filter(Project.user_id == user.id)
    )
    total = base.count()
    rows = (
        base.order_by(Calculation.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    items = []
    for calculation in rows:
        item = service.serialize_calculation(db, calculation)
        items.append(
            {
                "id": item["id"],
                "created_at": item["created_at"],
                "project": item["project"],
                "room_name": item["room"]["room_name"],
                "total_kw": item["calculation"]["conversions"]["total_kw"],
                "selected_tr": item["capacity"].get("selected_capacity_tr"),
            }
        )
    return {"total": total, "items": items}


@router.get("/{calculation_id}")
def get_assessment(
    calculation_id: str,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    record = service.get_assessment(db, calculation_id, user.id)
    if record is None:
        raise _not_found("Assessment not found")
    return record


@router.get("/{calculation_id}/export")
def export_assessment(
    calculation_id: str,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Machine-readable copy of the full saved record (data portability)."""
    record = service.get_assessment(db, calculation_id, user.id)
    if record is None:
        raise _not_found("Assessment not found")
    return Response(
        content=json.dumps(record, indent=2, ensure_ascii=False),
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="hvacision-{calculation_id[:8]}.json"'
        },
    )


@router.get("/{calculation_id}/report")
def download_report(
    calculation_id: str,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> Response:
    record = service.get_assessment(db, calculation_id, user.id)
    if record is None:
        raise _not_found("Assessment not found")
    pdf = generate_report_pdf(record)
    filename = f"hvacision-assessment-{calculation_id[:8]}.pdf"
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/{calculation_id}/ask")
def ask(
    calculation_id: str,
    payload: QuestionRequest,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    answer = service.ask(db, calculation_id, payload.question, user.id)
    if answer is None:
        raise _not_found("Assessment not found")
    return answer


@router.get("/{calculation_id}/jobs")
def explanation_jobs(
    calculation_id: str,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    try:
        return service.ai_job_status(db, calculation_id, user.id)
    except service.NotFoundError as exc:
        raise _not_found(str(exc))


@router.post("/{calculation_id}/explanations/refresh")
def refresh_explanations(
    calculation_id: str,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Regenerate explanations from saved numbers, never recalculate."""
    from ..ai import LLMClient, explain_role
    from ..queue import enqueue
    from ..models import AIJob

    try:
        calculation = service.owned_calculation(db, calculation_id, user.id)
    except service.NotFoundError as exc:
        raise _not_found(str(exc))

    if settings.ai_job_mode == "redis" and settings.ai_available:
        job_ids: list[str] = []
        for role in service.EXPLANATION_ROLES:
            job = AIJob(
                calculation_id=calculation.id,
                user_id=user.id,
                role=role,
                status="pending",
            )
            db.add(job)
            db.flush()
            job_ids.append(job.id)
        db.commit()
        for job_id in job_ids:
            try:
                enqueue(job_id)
            except Exception:
                pass
        return {"status": "pending", "job_ids": job_ids, "explanations": {}}

    record = service.get_assessment(db, calculation_id, user.id)
    client = LLMClient()
    explanations = {}
    for role in service.EXPLANATION_ROLES:
        try:
            explanations[role] = explain_role(role, record, client)
        except Exception:
            explanations[role] = explain_role(role, record, service.offline_client())
    calculation.explanations = explanations
    db.commit()
    return {"status": "completed", "explanations": explanations}
