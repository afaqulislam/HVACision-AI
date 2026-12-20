"""Initial production schema: users, projects, rooms, assessments, AI jobs, audit.

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-19
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("email", sa.String(200), nullable=False),
        sa.Column("hashed_password", sa.String(300), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, default=True),
        sa.Column("is_admin", sa.Boolean(), nullable=False, default=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "projects",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("project_name", sa.String(200), nullable=False),
        sa.Column("building_type", sa.String(80), nullable=False),
        sa.Column("location", sa.String(120), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_projects_user_id", "projects", ["user_id"])
    op.create_index("ix_projects_created_at", "projects", ["created_at"])

    op.create_table(
        "rooms",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column("room_name", sa.String(200), nullable=False),
        sa.Column("floor_level", sa.String(60), nullable=True),
        sa.Column("length_m", sa.Float(), nullable=False),
        sa.Column("width_m", sa.Float(), nullable=False),
        sa.Column("height_m", sa.Float(), nullable=False),
        sa.Column("orientation", sa.String(2), nullable=False),
        sa.Column("occupancy", sa.Integer(), nullable=False, default=0),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_rooms_project_id", "rooms", ["project_id"])

    op.create_table(
        "building_envelopes",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("room_id", sa.String(36), sa.ForeignKey("rooms.id"), nullable=False),
        sa.Column("wall_type", sa.String(80), nullable=False),
        sa.Column("roof_type", sa.String(80), nullable=False),
        sa.Column("window_area_m2", sa.Float(), nullable=False),
        sa.Column("glazing_type", sa.String(80), nullable=False),
        sa.Column("shading_type", sa.String(80), nullable=False),
    )
    op.create_index("ix_building_envelopes_room_id", "building_envelopes", ["room_id"])

    op.create_table(
        "calculations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("room_id", sa.String(36), sa.ForeignKey("rooms.id"), nullable=False),
        sa.Column("input_snapshot", sa.JSON(), nullable=False),
        sa.Column("method_id", sa.String(80), nullable=False),
        sa.Column("method_ids", sa.JSON(), nullable=False),
        sa.Column("sensible_load_w", sa.Float(), nullable=False),
        sa.Column("latent_load_w", sa.Float(), nullable=False),
        sa.Column("total_load_w", sa.Float(), nullable=False),
        sa.Column("total_kw", sa.Float(), nullable=False),
        sa.Column("total_btu_h", sa.Float(), nullable=False),
        sa.Column("total_tr", sa.Float(), nullable=False),
        sa.Column("component_breakdown", sa.JSON(), nullable=False),
        sa.Column("conversions", sa.JSON(), nullable=False),
        sa.Column("geometry", sa.JSON(), nullable=False),
        sa.Column("design_conditions", sa.JSON(), nullable=False),
        sa.Column("assumptions", sa.JSON(), nullable=False),
        sa.Column("omissions", sa.JSON(), nullable=False),
        sa.Column("method_limits", sa.JSON(), nullable=False),
        sa.Column("capacity", sa.JSON(), nullable=False),
        sa.Column("explanations", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_calculations_room_id", "calculations", ["room_id"])
    op.create_index("ix_calculations_created_at", "calculations", ["created_at"])

    op.create_table(
        "recommendations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("calculation_id", sa.String(36), sa.ForeignKey("calculations.id"), nullable=False),
        sa.Column("recommendation_type", sa.String(200), nullable=False),
        sa.Column("contributor_key", sa.String(80), nullable=False),
        sa.Column("contributor_label", sa.String(200), nullable=False),
        sa.Column("contribution_w", sa.Float(), nullable=False),
        sa.Column("contribution_pct", sa.Float(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("priority", sa.Integer(), nullable=False),
        sa.Column("method_id", sa.String(80), nullable=False),
    )
    op.create_index("ix_recommendations_calculation_id", "recommendations", ["calculation_id"])

    op.create_table(
        "ai_jobs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("calculation_id", sa.String(36), sa.ForeignKey("calculations.id"), nullable=False),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("role", sa.String(40), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, default="pending"),
        sa.Column("attempts", sa.Integer(), nullable=False, default=0),
        sa.Column("result", sa.JSON(), nullable=False),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_ai_jobs_calculation_id", "ai_jobs", ["calculation_id"])
    op.create_index("ix_ai_jobs_status", "ai_jobs", ["status"])
    op.create_index("ix_ai_jobs_created_at", "ai_jobs", ["created_at"])

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("action", sa.String(80), nullable=False),
        sa.Column("resource_id", sa.String(36), nullable=True),
        sa.Column("detail", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_audit_logs_user_id", "audit_logs", ["user_id"])
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"])
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"])


def downgrade() -> None:
    for table in (
        "audit_logs",
        "ai_jobs",
        "recommendations",
        "calculations",
        "building_envelopes",
        "rooms",
        "projects",
        "users",
    ):
        op.drop_table(table)
