"""SQLAlchemy entities for projects, rooms, snapshots, results and recommendations."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def new_id() -> str:
    return str(uuid.uuid4())


def now() -> datetime:
    # Naive UTC keeps both SQLite and PostgreSQL DateTime columns portable.
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(200), default="Guest")
    email: Mapped[str] = mapped_column(String(200), default="guest@hvacision.local", unique=True, index=True)
    hashed_password: Mapped[str | None] = mapped_column(String(300), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)

    projects: Mapped[list["Project"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    audit_logs: Mapped[list["AuditLog"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), index=True)
    project_name: Mapped[str] = mapped_column(String(200))
    building_type: Mapped[str] = mapped_column(String(80))
    location: Mapped[str] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now, index=True)

    user: Mapped[User] = relationship(back_populates="projects")
    rooms: Mapped[list["Room"]] = relationship(back_populates="project", cascade="all, delete-orphan")


class Room(Base):
    __tablename__ = "rooms"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"), index=True)
    room_name: Mapped[str] = mapped_column(String(200))
    floor_level: Mapped[str | None] = mapped_column(String(60), nullable=True)
    length_m: Mapped[float] = mapped_column(Float)
    width_m: Mapped[float] = mapped_column(Float)
    height_m: Mapped[float] = mapped_column(Float)
    orientation: Mapped[str] = mapped_column(String(2))
    occupancy: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)

    project: Mapped[Project] = relationship(back_populates="rooms")
    envelope: Mapped["BuildingEnvelope | None"] = relationship(
        back_populates="room", uselist=False, cascade="all, delete-orphan"
    )
    calculations: Mapped[list["Calculation"]] = relationship(
        back_populates="room", cascade="all, delete-orphan"
    )


class BuildingEnvelope(Base):
    __tablename__ = "building_envelopes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    room_id: Mapped[str] = mapped_column(String(36), ForeignKey("rooms.id"), index=True)
    wall_type: Mapped[str] = mapped_column(String(80))
    roof_type: Mapped[str] = mapped_column(String(80))
    window_area_m2: Mapped[float] = mapped_column(Float)
    glazing_type: Mapped[str] = mapped_column(String(80))
    shading_type: Mapped[str] = mapped_column(String(80))

    room: Mapped[Room] = relationship(back_populates="envelope")


class Calculation(Base):
    __tablename__ = "calculations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    room_id: Mapped[str] = mapped_column(String(36), ForeignKey("rooms.id"), index=True)
    input_snapshot: Mapped[dict] = mapped_column(JSON, default=dict)
    method_id: Mapped[str] = mapped_column(String(80))
    method_ids: Mapped[dict] = mapped_column(JSON, default=dict)
    sensible_load_w: Mapped[float] = mapped_column(Float)
    latent_load_w: Mapped[float] = mapped_column(Float)
    total_load_w: Mapped[float] = mapped_column(Float)
    total_kw: Mapped[float] = mapped_column(Float)
    total_btu_h: Mapped[float] = mapped_column(Float)
    total_tr: Mapped[float] = mapped_column(Float)
    component_breakdown: Mapped[list] = mapped_column(JSON, default=list)
    conversions: Mapped[dict] = mapped_column(JSON, default=dict)
    geometry: Mapped[dict] = mapped_column(JSON, default=dict)
    design_conditions: Mapped[dict] = mapped_column(JSON, default=dict)
    assumptions: Mapped[list] = mapped_column(JSON, default=list)
    omissions: Mapped[list] = mapped_column(JSON, default=list)
    method_limits: Mapped[list] = mapped_column(JSON, default=list)
    capacity: Mapped[dict] = mapped_column(JSON, default=dict)
    explanations: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now, index=True)

    room: Mapped[Room] = relationship(back_populates="calculations")
    recommendations: Mapped[list["Recommendation"]] = relationship(
        back_populates="calculation", cascade="all, delete-orphan"
    )


class Recommendation(Base):
    __tablename__ = "recommendations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    calculation_id: Mapped[str] = mapped_column(String(36), ForeignKey("calculations.id"), index=True)
    recommendation_type: Mapped[str] = mapped_column(String(200))
    contributor_key: Mapped[str] = mapped_column(String(80))
    contributor_label: Mapped[str] = mapped_column(String(200))
    contribution_w: Mapped[float] = mapped_column(Float)
    contribution_pct: Mapped[float] = mapped_column(Float)
    description: Mapped[Text] = mapped_column(Text)
    priority: Mapped[int] = mapped_column(Integer)
    method_id: Mapped[str] = mapped_column(String(80))

    calculation: Mapped[Calculation] = relationship(back_populates="recommendations")


class AIJob(Base):
    """Durable explanation job. Numeric results are never stored here."""

    __tablename__ = "ai_jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    calculation_id: Mapped[str] = mapped_column(String(36), ForeignKey("calculations.id"), index=True)
    user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    role: Mapped[str] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    result: Mapped[dict] = mapped_column(JSON, default=dict)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)


class AuditLog(Base):
    """Security-relevant actions, retained for investigation."""

    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(80), index=True)
    resource_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now, index=True)

    user: Mapped[User | None] = relationship(back_populates="audit_logs")
