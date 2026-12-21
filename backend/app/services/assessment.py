"""Assessment orchestration service.

Order follows the PRD workflow: validation -> deterministic calculation ->
capacity guidance -> energy recommendations -> persistence -> AI explanations.
Numeric results are committed before any AI call, so an AI failure cannot
change or remove them. When Redis is configured, explanations run as durable
background jobs and the API returns numbers immediately.
"""

from __future__ import annotations

import copy
import logging
from typing import Any

from sqlalchemy import select

from sqlalchemy.orm import Session

from ..ai import LLMClient, LLMUnavailable, answer_question, explain_role, run_validation_agent
from ..audit import log_action
from ..config import settings
from ..engine import (
    build_capacity_guidance,
    build_recommendations,
    build_validated_inputs,
    calculate_load,
    validate_input,
)
from ..models import AIJob, BuildingEnvelope, Calculation, Project, Recommendation, Room
from ..queue import enqueue

logger = logging.getLogger("hvacision.ai_jobs")

EXPLANATION_ROLES = ("thermal", "hvac", "energy", "report")


class NotFoundError(LookupError):
    """Raised when a resource does not exist or is not owned by the caller."""


def serialize_project(project: Project) -> dict[str, Any]:
    return {
        "id": project.id,
        "project_name": project.project_name,
        "building_type": project.building_type,
        "location": project.location,
        "created_at": project.created_at.isoformat() if project.created_at else None,
    }


def serialize_room(room: Room) -> dict[str, Any]:
    return {
        "id": room.id,
        "room_name": room.room_name,
        "floor_level": room.floor_level,
        "length_m": room.length_m,
        "width_m": room.width_m,
        "height_m": room.height_m,
        "orientation": room.orientation,
        "occupancy": room.occupancy,
        "envelope": {
            "wall_type": room.envelope.wall_type,
            "roof_type": room.envelope.roof_type,
            "window_area_m2": room.envelope.window_area_m2,
            "glazing_type": room.envelope.glazing_type,
            "shading_type": room.envelope.shading_type,
        } if room.envelope else None,
    }


def serialize_calculation(db: Session, calculation: Calculation) -> dict[str, Any]:
    room = db.get(Room, calculation.room_id)
    project = db.get(Project, room.project_id) if room else None
    recommendations = [
        {
            "id": rec.id,
            "recommendation_type": rec.recommendation_type,
            "contributor_key": rec.contributor_key,
            "contributor_label": rec.contributor_label,
            "contribution_w": rec.contribution_w,
            "contribution_pct": rec.contribution_pct,
            "description": rec.description,
            "priority": rec.priority,
            "method_id": rec.method_id,
        }
        for rec in calculation.recommendations
    ]
    return {
        "id": calculation.id,
        "project_id": project.id if project else None,
        "room_id": room.id if room else None,
        "created_at": calculation.created_at.isoformat() if calculation.created_at else None,
        "project": serialize_project(project) if project else {},
        "room": serialize_room(room) if room else {},
        "input_snapshot": calculation.input_snapshot,
        "calculation": {
            "sensible_load_w": calculation.sensible_load_w,
            "latent_load_w": calculation.latent_load_w,
            "total_load_w": calculation.total_load_w,
            "conversions": calculation.conversions,
            "component_breakdown": calculation.component_breakdown,
            "geometry": calculation.geometry,
            "design_conditions": calculation.design_conditions,
            "assumptions": calculation.assumptions,
            "omissions": calculation.omissions,
            "method_id": calculation.method_id,
            "method_ids": calculation.method_ids,
            "method_limits": calculation.method_limits,
        },
        "capacity": calculation.capacity,
        "recommendations": recommendations,
        "explanations": calculation.explanations or {},
    }


# ---------------------------------------------------------------------------
# Ownership helpers. Passing user_id=None is used only by trusted workers.
# ---------------------------------------------------------------------------

def owned_project(db: Session, project_id: str, user_id: str | None) -> Project:
    project = db.get(Project, project_id)
    if project is None or (user_id is not None and project.user_id != user_id):
        raise NotFoundError("Project not found")
    return project


def owned_calculation(db: Session, calculation_id: str, user_id: str | None) -> Calculation:
    calculation = db.get(Calculation, calculation_id)
    if calculation is None:
        raise NotFoundError("Assessment not found")
    room = db.get(Room, calculation.room_id)
    project = db.get(Project, room.project_id) if room else None
    if project is None or (user_id is not None and project.user_id != user_id):
        raise NotFoundError("Assessment not found")
    return calculation


def get_project(db: Session, project_id: str, user_id: str | None = None) -> Project | None:
    project = db.get(Project, project_id)
    if project is None or (user_id is not None and project.user_id != user_id):
        return None
    return project


def list_projects(db: Session, user_id: str | None = None) -> list[dict[str, Any]]:
    statement = select(Project)
    if user_id is not None:
        statement = statement.where(Project.user_id == user_id)
    projects = db.scalars(statement.order_by(Project.created_at.desc())).all()
    result = []
    for project in projects:
        data = serialize_project(project)
        data["assessment_count"] = sum(len(room.calculations) for room in project.rooms)
        result.append(data)
    return result


def get_project_detail(db: Session, project_id: str, user_id: str | None = None) -> dict[str, Any] | None:
    project = get_project(db, project_id, user_id)
    if project is None:
        return None
    data = serialize_project(project)
    assessments = []
    for room in project.rooms:
        for calculation in room.calculations:
            item = serialize_calculation(db, calculation)
            item["validation"] = {"valid": True, "issues": [], "error_messages": []}
            assessments.append(item)
    assessments.sort(key=lambda item: item.get("created_at") or "", reverse=True)
    data["assessments"] = assessments
    return data


def _ai_client(use_ai: bool) -> LLMClient:
    if use_ai:
        return LLMClient()
    local_settings = copy.copy(settings)
    local_settings.ai_enabled = False
    return LLMClient(local_settings)


def offline_client() -> LLMClient:
    """A client that always produces deterministic grounded text."""
    return _ai_client(False)


def _create_jobs(db: Session, calculation: Calculation, user_id: str | None) -> list[str]:
    """Create durable AI explanation jobs; caller enqueues after commit."""
    job_ids: list[str] = []
    for role in EXPLANATION_ROLES:
        job = AIJob(
            calculation_id=calculation.id,
            user_id=user_id,
            role=role,
            status="pending",
        )
        db.add(job)
        db.flush()
        job_ids.append(job.id)
    return job_ids


def process_ai_job(db: Session, job_id: str) -> dict[str, Any]:
    """Generate one grounded explanation and persist it (worker entry point)."""
    from ..metrics import AI_JOBS_TOTAL

    job = db.get(AIJob, job_id)
    if job is None:
        raise NotFoundError("AI job not found")
    if job.status in ("completed", "running"):
        return {"job_id": job_id, "status": job.status}
    job.status = "running"
    job.attempts += 1
    db.commit()
    try:
        record = get_assessment(db, job.calculation_id)
        if record is None:
            raise NotFoundError("Assessment not found")
        explanation = explain_role(job.role, record)
        job.result = explanation
        job.status = "completed"
        job.error = None
        calculation = db.get(Calculation, job.calculation_id)
        existing = dict(calculation.explanations or {})
        existing[job.role] = explanation
        calculation.explanations = existing
        db.commit()
        AI_JOBS_TOTAL.labels("completed").inc()
    except Exception as exc:  # keep the deterministic fallback available
        job.status = "failed"
        # Provider/HTTP diagnostics belong in server logs, not in job status
        # responses that the browser displays.
        if isinstance(exc, LLMUnavailable):
            job.error = str(exc)
        else:
            logger.exception("AI job %s failed", job_id)
            job.error = "Explanation generation failed; deterministic notes are shown."
        try:
            record = get_assessment(db, job.calculation_id)
            fallback_client = _ai_client(False)
            job.result = explain_role(job.role, record or {}, fallback_client)
        except Exception:
            job.result = {"role": job.role, "text": "Explanation unavailable.", "source": "deterministic"}
        db.commit()
        AI_JOBS_TOTAL.labels("failed").inc()
    return {"job_id": job_id, "status": job.status}


def ai_job_status(db: Session, calculation_id: str, user_id: str | None = None) -> dict[str, Any]:
    calculation = owned_calculation(db, calculation_id, user_id)
    jobs = db.scalars(
        select(AIJob).where(AIJob.calculation_id == calculation.id).order_by(AIJob.created_at)
    ).all()
    return {
        "mode": settings.ai_job_mode,
        "jobs": [
            {
                "id": job.id,
                "role": job.role,
                "status": job.status,
                "attempts": job.attempts,
                "error": job.error,
            }
            for job in jobs
        ],
    }


def create_assessment(
    db: Session,
    payload: dict[str, Any],
    project_id: str | None,
    user_id: str,
    use_ai: bool = True,
) -> dict[str, Any]:
    """Validate, calculate, persist and explain one single-room assessment."""
    if project_id:
        project = get_project(db, project_id, user_id)
        if project is None:
            raise NotFoundError("Project not found")
    else:
        if not payload.get("project_name"):
            return {
                "valid": False,
                "validation": {
                    "valid": False,
                    "error_messages": ["project_name: a project name or valid project_id is required"],
                    "issues": [{"field": "project_name", "message": "is required"}],
                },
            }
        project = Project(
            user_id=user_id,
            project_name=str(payload["project_name"]).strip(),
            building_type=str(payload.get("building_type") or "residential"),
            location=str(payload.get("location") or "Karachi"),
        )
        db.add(project)
        db.flush()

    for field in ("project_name", "building_type", "location"):
        if not payload.get(field):
            payload[field] = getattr(project, field)

    validation = validate_input(payload)
    agent_validation = run_validation_agent(validation)
    if not validation.valid:
        return {"valid": False, "validation": agent_validation}

    inputs = build_validated_inputs(validation)
    result = calculate_load(inputs)
    capacity = build_capacity_guidance(
        result["total_load_w"], result["conversions"]["total_kw"]
    )
    recommendations = build_recommendations(result["component_breakdown"])

    room = Room(
        project_id=project.id,
        room_name=str(inputs.room_name),
        floor_level=inputs.floor_level,
        length_m=inputs.length_m,
        width_m=inputs.width_m,
        height_m=inputs.height_m,
        orientation=inputs.orientation,
        occupancy=inputs.occupants,
    )
    db.add(room)
    db.flush()

    db.add(
        BuildingEnvelope(
            room_id=room.id,
            wall_type=inputs.wall_type,
            roof_type=inputs.roof_type,
            window_area_m2=inputs.window_area_m2,
            glazing_type=inputs.glazing_type,
            shading_type=inputs.shading_type,
        )
    )

    conversions = result["conversions"]
    calculation = Calculation(
        room_id=room.id,
        input_snapshot=inputs.as_snapshot(),
        method_id=result["method_id"],
        method_ids=result["method_ids"],
        sensible_load_w=result["sensible_load_w"],
        latent_load_w=result["latent_load_w"],
        total_load_w=result["total_load_w"],
        total_kw=conversions["total_kw"],
        total_btu_h=conversions["total_btu_h"],
        total_tr=conversions["total_tr"],
        component_breakdown=result["component_breakdown"],
        conversions=conversions,
        geometry=result["geometry"],
        design_conditions=result["design_conditions"],
        assumptions=result["assumptions"],
        omissions=result["omissions"],
        method_limits=result["method_limits"],
        capacity=capacity,
        explanations={},
    )
    db.add(calculation)
    db.flush()

    for rec in recommendations:
        db.add(
            Recommendation(
                calculation_id=calculation.id,
                recommendation_type=rec["recommendation_type"],
                contributor_key=rec["contributor_key"],
                contributor_label=rec["contributor_label"],
                contribution_w=rec["contribution_w"],
                contribution_pct=rec["contribution_pct"],
                description=rec["description"],
                priority=rec["priority"],
                method_id=rec["method_id"],
            )
        )

    log_action(db, "assessment.created", user_id, calculation.id, project.project_name)
    db.commit()

    try:
        from ..metrics import CALCULATIONS_TOTAL

        CALCULATIONS_TOTAL.inc()
    except Exception:
        pass

    record = serialize_calculation(db, calculation)
    record["validation"] = agent_validation

    # Async mode: explanations run in a worker, so return numbers immediately.
    if use_ai and settings.ai_job_mode == "redis" and settings.ai_available:
        job_ids = _create_jobs(db, calculation, user_id)
        db.commit()
        # Enqueue only after the job rows are committed to avoid a worker race.
        for job_id in job_ids:
            try:
                enqueue(job_id)
            except Exception:
                logger.exception("Failed to enqueue AI job %s", job_id)
        record["explanations_status"] = "pending"
        record["ai_job_ids"] = job_ids
        return {"valid": True, "record": record}

    # Sync/dev mode: deterministic fallback text if the provider is unavailable.
    client = _ai_client(use_ai)
    explanations: dict[str, Any] = {}
    for role in EXPLANATION_ROLES:
        try:
            explanations[role] = explain_role(role, record, client)
        except Exception as exc:  # AI must never break saved numbers
            fallback_client = _ai_client(False)
            explanations[role] = explain_role(role, record, fallback_client)
            explanations[role]["status"] = "error"
            explanations[role]["message"] = str(exc)
    calculation.explanations = explanations
    db.commit()

    record = serialize_calculation(db, calculation)
    record["validation"] = agent_validation
    record["explanations_status"] = "completed"
    return {"valid": True, "record": record}


def get_assessment(db: Session, calculation_id: str, user_id: str | None = None) -> dict[str, Any] | None:
    try:
        calculation = owned_calculation(db, calculation_id, user_id)
    except NotFoundError:
        return None
    return serialize_calculation(db, calculation)


def ask(
    db: Session,
    calculation_id: str,
    question: str,
    user_id: str | None = None,
    use_ai: bool = True,
) -> dict[str, Any] | None:
    record = get_assessment(db, calculation_id, user_id)
    if record is None:
        return None
    log_action(db, "assessment.ask", user_id, calculation_id, question[:200])
    db.commit()
    return answer_question(record, question, _ai_client(use_ai))
