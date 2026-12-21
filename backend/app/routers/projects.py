"""Project management endpoints (PRD FR-01), scoped to the signed-in user."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from ..audit import log_action
from ..auth import current_user
from ..database import get_db
from ..models import Project, User
from ..schemas import ProjectCreate
from ..services import assessment as service

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.post("", status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    project = Project(
        user_id=user.id,
        project_name=payload.project_name.strip(),
        building_type=payload.building_type,
        location=payload.location,
    )
    db.add(project)
    db.flush()
    log_action(db, "project.created", user.id, project.id, project.project_name)
    db.commit()
    data = service.serialize_project(project)
    data["assessment_count"] = 0
    return data


@router.get("")
def list_projects(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    projects = service.list_projects(db, user.id)
    total = len(projects)
    return {"total": total, "items": projects[offset : offset + limit]}


@router.get("/{project_id}")
def get_project(
    project_id: str,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    detail = service.get_project_detail(db, project_id, user.id)
    if detail is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return detail


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: str,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> Response:
    project = service.get_project(db, project_id, user.id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    log_action(db, "project.deleted", user.id, project.id, project.project_name)
    db.delete(project)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
