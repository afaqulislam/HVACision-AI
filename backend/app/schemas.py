"""Request/response schemas.

Field ranges are checked by the validation tool so that errors can name the
field and the allowed range (PRD AC-02.2). Authentication uses httpOnly
cookies in the browser and Bearer tokens for API/test clients.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator


class ProjectCreate(BaseModel):
    project_name: str = Field(min_length=1, max_length=200)
    building_type: str = Field(default="residential", max_length=80)
    location: str = Field(default="Karachi", max_length=120)

    @field_validator("project_name")
    @classmethod
    def stripped(cls, value: str) -> str:
        return value.strip()


class AssessmentInput(BaseModel):
    project_id: str | None = None
    project_name: str | None = None
    building_type: str | None = None
    location: str | None = None
    room_name: str | None = None
    floor_level: str | None = None
    length_m: Any = None
    width_m: Any = None
    height_m: Any = None
    wall_type: Any = None
    roof_type: Any = None
    window_area_m2: Any = None
    orientation: Any = None
    glazing_type: Any = None
    shading_type: Any = None
    occupants: Any = None
    lighting_w: Any = None
    equipment_w: Any = None
    indoor_db_c: Any = None
    indoor_rh_pct: Any = None
    outdoor_db_c: Any = None
    outdoor_wb_c: Any = None
    outdoor_rh_pct: Any = None
    ventilation_lps_per_person: Any = None
    infiltration_ach: Any = None
    units: str | None = "SI"
    sources: dict[str, str] | None = None
    use_ai: bool = True

    def to_payload(self) -> dict[str, Any]:
        data = self.model_dump()
        data.pop("project_id", None)
        data.pop("use_ai", None)
        data["sources"] = data.get("sources") or {}
        return data


class QuestionRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class RegisterRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    email: str = Field(pattern=EMAIL_PATTERN, max_length=200)
    password: str = Field(min_length=10, max_length=200)

    @field_validator("name", "email")
    @classmethod
    def normalize(cls, value: str) -> str:
        cleaned = value.strip()
        return cleaned.lower() if "@" in cleaned else cleaned


class LoginRequest(BaseModel):
    email: str = Field(pattern=EMAIL_PATTERN, max_length=200)
    password: str = Field(min_length=1, max_length=200)

    @field_validator("email")
    @classmethod
    def normalize(cls, value: str) -> str:
        return value.strip().lower()


class RefreshRequest(BaseModel):
    refresh_token: str | None = None  # falls back to the httpOnly cookie


class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    is_admin: bool
    created_at: str | None = None

    model_config = {"from_attributes": True}

    @field_validator("created_at", mode="before")
    @classmethod
    def serialize_datetime(cls, value: Any) -> Any:
        return value.isoformat() if hasattr(value, "isoformat") else value


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse
