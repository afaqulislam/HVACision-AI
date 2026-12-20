"""Invalid-input tests required by PRD M5 and section 13."""

from __future__ import annotations

import pytest

from app.engine import validate_input
from app.engine import constants as C


def _invalid_fields(payload: dict) -> set[str]:
    result = validate_input(payload)
    assert not result.valid
    return {issue.field for issue in result.issues}


def test_missing_required_field_is_named(sample_payload):
    payload = dict(sample_payload)
    payload.pop("length_m")
    assert "length_m" in _invalid_fields(payload)


def test_negative_dimension_is_named_with_range(sample_payload):
    payload = dict(sample_payload, width_m=-4)
    result = validate_input(payload)
    assert "width_m" in {i.field for i in result.issues}
    assert all(i.allowed_range for i in result.issues if i.field == "width_m")


def test_window_larger_than_wall_is_flagged(sample_payload):
    payload = dict(sample_payload, window_area_m2=100)
    result = validate_input(payload)
    issue = next(i for i in result.issues if i.field == "window_area_m2")
    assert "larger than the gross wall area" in issue.message


def test_mixed_units_are_rejected(sample_payload):
    payload = dict(sample_payload, length_m="6 m")
    result = validate_input(payload)
    issue = next(i for i in result.issues if i.field == "length_m")
    assert "Mixed units" in issue.message


def test_wet_bulb_above_dry_bulb_is_flagged(sample_payload):
    payload = dict(sample_payload, outdoor_wb_c=45)
    assert "outdoor_wb_c" in _invalid_fields(payload)


def test_source_label_present_for_every_saved_input(sample_payload):
    result = validate_input(sample_payload)
    assert result.valid
    for key in ("length_m", "occupants", "outdoor_wb_c", "indoor_rh_pct"):
        assert result.sources[key] in C.VALID_SOURCES


def test_missing_humidity_is_recorded_as_omitted(sample_payload):
    payload = dict(sample_payload)
    payload.pop("outdoor_wb_c")
    result = validate_input(payload)
    assert result.valid
    assert "outdoor_wb_c" in result.omissions
    assert "outdoor_rh_pct" in result.omissions
    assert result.values["outdoor_wb_c"] is None
