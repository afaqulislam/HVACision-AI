"""Deterministic input validation for a single-room assessment.

The Input Validation Agent uses this module as its tool. It never repairs or
invents a value: it reports issues with the field name and the allowed range,
and returns normalized values only when every error is resolved.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from numbers import Real
from typing import Any, Mapping

from . import constants as C

SOURCE_FIELDS = (
    "project_name", "building_type", "location", "room_name", "floor_level",
    "length_m", "width_m", "height_m", "wall_type", "roof_type",
    "window_area_m2", "orientation", "glazing_type", "shading_type",
    "occupants", "lighting_w", "equipment_w", "indoor_db_c", "indoor_rh_pct",
    "outdoor_db_c", "outdoor_wb_c", "outdoor_rh_pct",
    "ventilation_lps_per_person", "infiltration_ach",
)


@dataclass(frozen=True)
class Issue:
    field: str
    message: str
    allowed_range: str | None = None
    severity: str = "error"

    def as_dict(self) -> dict[str, Any]:
        return {
            "field": self.field,
            "message": self.message,
            "allowed_range": self.allowed_range,
            "severity": self.severity,
        }


@dataclass
class ValidationResult:
    valid: bool
    issues: list[Issue] = field(default_factory=list)
    values: dict[str, Any] = field(default_factory=dict)
    sources: dict[str, str] = field(default_factory=dict)
    omissions: list[str] = field(default_factory=list)

    @property
    def error_messages(self) -> list[str]:
        messages = []
        for issue in self.issues:
            suffix = f" Allowed: {issue.allowed_range}." if issue.allowed_range else ""
            messages.append(f"{issue.field}: {issue.message}.{suffix}")
        return messages

    def as_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "issues": [i.as_dict() for i in self.issues],
            "error_messages": self.error_messages,
            "values": self.values,
            "sources": self.sources,
            "omissions": self.omissions,
        }


@dataclass
class ValidatedInputs:
    """Normalized SI inputs. Constructed only from a successful validation."""

    project_name: str
    building_type: str
    location: str
    room_name: str
    floor_level: str | None
    length_m: float
    width_m: float
    height_m: float
    wall_type: str
    roof_type: str
    window_area_m2: float
    orientation: str
    glazing_type: str
    shading_type: str
    occupants: int
    lighting_w: float
    equipment_w: float
    indoor_db_c: float
    outdoor_db_c: float
    indoor_rh_pct: float
    outdoor_wb_c: float | None = None
    outdoor_rh_pct: float | None = None
    ventilation_lps_per_person: float | None = None
    infiltration_ach: float | None = None
    sources: dict[str, str] = field(default_factory=dict)

    def as_snapshot(self) -> dict[str, Any]:
        snapshot = {
            k: v for k, v in vars(self).items() if k != "sources"
        }
        snapshot["input_sources"] = dict(self.sources)
        return snapshot


def _is_number(value: Any) -> bool:
    return isinstance(value, Real) and not isinstance(value, bool)


def _read_number(
    payload: Mapping[str, Any],
    issues: list[Issue],
    key: str,
    label: str,
    low: float,
    high: float,
    *,
    required: bool = True,
    integer: bool = False,
) -> float | None:
    """Read a plain SI number. Mixed-unit strings are rejected, not parsed."""
    value = payload.get(key)
    if value is None or value == "":
        if required:
            issues.append(Issue(key, f"{label} is required"))
        return None
    if isinstance(value, str):
        text = value.strip()
        stripped = text.replace(".", "", 1).replace("-", "", 1)
        if not stripped.isdigit():
            issues.append(
                Issue(
                    key,
                    f"{label} must be a plain SI number (no unit suffix). Mixed units are not accepted",
                    f"{low} to {high}",
                )
            )
            return None
        value = float(text)
    if not _is_number(value):
        issues.append(Issue(key, f"{label} must be a number", f"{low} to {high}"))
        return None
    number = float(value)
    if number < low or number > high:
        issues.append(Issue(key, f"{label} is outside the allowed range", f"{low} to {high}"))
        return None
    if integer and not number.is_integer():
        issues.append(Issue(key, f"{label} must be a whole number", f"{low:.0f} to {high:.0f}"))
        return None
    return int(number) if integer else number


def _read_text(
    payload: Mapping[str, Any], issues: list[Issue], key: str, label: str, *, required: bool = True
) -> str | None:
    value = payload.get(key)
    if value is None or not str(value).strip():
        if required:
            issues.append(Issue(key, f"{label} is required"))
        return None
    return str(value).strip()[:200]


def _read_enum(
    payload: Mapping[str, Any], issues: list[Issue], key: str, label: str, allowed: Mapping[str, Any]
) -> str | None:
    value = payload.get(key)
    if value is None or not str(value).strip():
        issues.append(Issue(key, f"{label} is required"))
        return None
    value = str(value).strip()
    if value not in allowed:
        issues.append(Issue(key, f"{label} is not a supported selection", ", ".join(allowed.keys())))
        return None
    return value


def validate_input(payload: Mapping[str, Any]) -> ValidationResult:
    """Validate a raw request payload and return issues plus normalized values."""
    issues: list[Issue] = []

    units = payload.get("units")
    if units is not None and str(units).strip().lower() not in {"si", "metric"}:
        issues.append(
            Issue("units", "Only SI units are accepted for calculation inputs", "SI / metric")
        )

    project_name = _read_text(payload, issues, "project_name", "Project name")
    building_type = _read_text(payload, issues, "building_type", "Building type")
    location = _read_text(payload, issues, "location", "City / location")
    room_name = _read_text(payload, issues, "room_name", "Room name")
    floor_level = _read_text(payload, issues, "floor_level", "Floor level", required=False)

    length = _read_number(payload, issues, "length_m", "Room length", 1.0, 50.0)
    width = _read_number(payload, issues, "width_m", "Room width", 1.0, 50.0)
    height = _read_number(payload, issues, "height_m", "Room height", 2.0, 10.0)

    wall_type = _read_enum(payload, issues, "wall_type", "Wall construction", C.WALL_TYPES)
    roof_type = _read_enum(payload, issues, "roof_type", "Roof construction", C.ROOF_TYPES)
    glazing_type = _read_enum(payload, issues, "glazing_type", "Glazing type", C.GLAZING_TYPES)
    shading_type = _read_enum(payload, issues, "shading_type", "Shading type", C.SHADING_TYPES)

    orientation = payload.get("orientation")
    if orientation is None or not str(orientation).strip():
        issues.append(Issue("orientation", "Orientation is required"))
        orientation = None
    else:
        orientation = str(orientation).strip().upper()
        if orientation not in C.ORIENTATIONS:
            issues.append(
                Issue("orientation", "Orientation is not supported", ", ".join(C.ORIENTATIONS))
            )
            orientation = None

    window_area = _read_number(payload, issues, "window_area_m2", "Window area", 0.0, 1000.0)
    occupants = _read_number(payload, issues, "occupants", "Occupants", 0, 100, integer=True)
    lighting = _read_number(payload, issues, "lighting_w", "Lighting load", 0.0, 100000.0)
    equipment = _read_number(payload, issues, "equipment_w", "Equipment load", 0.0, 100000.0)

    indoor_db = _read_number(payload, issues, "indoor_db_c", "Indoor design temperature", 16.0, 30.0)
    outdoor_db = _read_number(payload, issues, "outdoor_db_c", "Outdoor design dry-bulb temperature", 20.0, 55.0)
    indoor_rh = _read_number(
        payload, issues, "indoor_rh_pct", "Indoor relative humidity", 0.0, 100.0,
        required=False,
    )
    outdoor_wb = _read_number(
        payload, issues, "outdoor_wb_c", "Outdoor wet-bulb temperature", -10.0, 45.0,
        required=False,
    )
    outdoor_rh = _read_number(
        payload, issues, "outdoor_rh_pct", "Outdoor relative humidity", 0.0, 100.0,
        required=False,
    )
    ventilation = _read_number(
        payload, issues, "ventilation_lps_per_person", "Outdoor air per person", 0.0, 50.0,
        required=False,
    )
    infiltration = _read_number(
        payload, issues, "infiltration_ach", "Infiltration rate", 0.0, 20.0, required=False
    )

    omissions: list[str] = []
    if indoor_rh is None:
        indoor_rh = C.INDOOR_RH_DEFAULT_PCT
        omissions.append("indoor_rh_pct")
    if outdoor_wb is None and outdoor_rh is None:
        omissions.append("outdoor_wb_c")
        omissions.append("outdoor_rh_pct")

    # Cross-field checks. These are reported, never silently corrected.
    if length is not None and width is not None and height is not None and window_area is not None:
        gross_wall = 2.0 * (length + width) * height
        if window_area > gross_wall:
            issues.append(
                Issue(
                    "window_area_m2",
                    "Window area is larger than the gross wall area",
                    f"0 to {round(gross_wall, 2)} m2",
                )
            )
    if outdoor_db is not None and indoor_db is not None and outdoor_db <= indoor_db:
        issues.append(
            Issue(
                "outdoor_db_c",
                "Outdoor dry-bulb must be higher than indoor design temperature for a cooling load",
                f"above {indoor_db}",
            )
        )
    if outdoor_db is not None and outdoor_wb is not None and outdoor_wb > outdoor_db:
        issues.append(
            Issue(
                "outdoor_wb_c",
                "Wet-bulb temperature cannot exceed dry-bulb temperature",
                f"-10 to {outdoor_db}",
            )
        )

    supplied_sources = payload.get("sources") or {}
    sources: dict[str, str] = {}
    if not isinstance(supplied_sources, Mapping):
        supplied_sources = {}
    for key in SOURCE_FIELDS:
        value = supplied_sources.get(key)
        if key in payload and payload.get(key) not in (None, ""):
            sources[key] = value if value in C.VALID_SOURCES else C.SOURCE_USER
        else:
            sources[key] = value if value in C.VALID_SOURCES else C.SOURCE_ASSUMED

    result = ValidationResult(valid=not issues, issues=issues, sources=sources, omissions=list(omissions))

    if issues:
        return result

    result.values = {
        "project_name": project_name,
        "building_type": building_type,
        "location": location,
        "room_name": room_name,
        "floor_level": floor_level,
        "length_m": length,
        "width_m": width,
        "height_m": height,
        "wall_type": wall_type,
        "roof_type": roof_type,
        "window_area_m2": window_area,
        "orientation": orientation,
        "glazing_type": glazing_type,
        "shading_type": shading_type,
        "occupants": occupants,
        "lighting_w": lighting,
        "equipment_w": equipment,
        "indoor_db_c": indoor_db,
        "indoor_rh_pct": indoor_rh,
        "outdoor_db_c": outdoor_db,
        "outdoor_wb_c": outdoor_wb,
        "outdoor_rh_pct": outdoor_rh,
        "ventilation_lps_per_person": ventilation,
        "infiltration_ach": infiltration,
    }
    result.values["input_sources"] = dict(sources)
    return result


def build_validated_inputs(result: ValidationResult) -> ValidatedInputs:
    """Build the normalized input object from a successful validation result."""
    if not result.valid:
        raise ValueError("Cannot build inputs from an invalid validation result")
    values = dict(result.values)
    values.pop("input_sources", None)
    return ValidatedInputs(**values, sources=dict(result.sources))
