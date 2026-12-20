"""Calculation-engine tests. Independent of any LLM (PRD section 13)."""

from __future__ import annotations

import pytest

from app.engine import calculate_load
from app.engine import constants as C
from app.engine.load import humidity_ratio_from_rh, humidity_ratio_from_wet_bulb
from app.engine.validation import build_validated_inputs, validate_input


def _calculate(payload: dict) -> dict:
    validation = validate_input(payload)
    assert validation.valid, validation.error_messages
    return calculate_load(build_validated_inputs(validation))


def test_geometry(sample_payload):
    result = _calculate(sample_payload)
    assert result["geometry"]["floor_area_m2"] == 24.0
    assert result["geometry"]["volume_m3"] == 72.0
    assert result["geometry"]["gross_wall_area_m2"] == 60.0
    assert result["geometry"]["net_wall_area_m2"] == 56.0


def test_determinism(sample_payload):
    assert _calculate(sample_payload) == _calculate(sample_payload)


def test_total_equals_sensible_plus_latent(sample_payload):
    result = _calculate(sample_payload)
    assert result["total_load_w"] == round(
        result["sensible_load_w"] + result["latent_load_w"], 2
    )


def test_reference_case_at_1_within_tolerance(sample_payload):
    """Independent arithmetic check of the Karachi demo room (AT-1, OQ-4)."""
    # Hand calculation using the documented inputs, not engine helpers.
    delta_t = 40.0 - 24.0
    q_wall = 2.0 * (2 * (6 + 4) * 3 - 4) * (delta_t + (0.60 * 450 / 17 - 3))
    q_roof = 2.5 * (6 * 4) * (delta_t + (0.85 * 600 / 17 - 3))
    q_window_cond = 5.7 * 4 * delta_t
    q_window_solar = 4 * 0.85 * 450 * 1.0
    q_internal_sensible = 3 * 75 + 120 + 400
    q_internal_latent = 3 * 55
    expected_sensible = q_wall + q_roof + q_window_cond + q_window_solar + q_internal_sensible
    expected_total = expected_sensible + q_internal_latent

    result = _calculate(sample_payload)
    assert abs(result["sensible_load_w"] - expected_sensible) <= C.REFERENCE_TOLERANCE * expected_sensible
    assert abs(result["total_load_w"] - expected_total) <= C.REFERENCE_TOLERANCE * expected_total


def test_unit_conversions_use_prd_equivalence(sample_payload):
    result = _calculate(sample_payload)
    conversions = result["conversions"]
    assert conversions["total_kw"] == round(result["total_load_w"] / 1000, 3)
    assert conversions["total_btu_h"] == round(result["total_load_w"] * (12000 / 3517), 1)
    assert conversions["total_tr"] == round(result["total_load_w"] / 3517, 3)


def test_component_breakdown_has_method_labels(sample_payload):
    result = _calculate(sample_payload)
    keys = {item["key"] for item in result["component_breakdown"]}
    assert {"walls", "roof", "window_solar", "people_latent"} <= keys
    assert all(item["method_id"] for item in result["component_breakdown"])
    assert result["method_id"] == C.METHOD_IDS["aggregation"]


def test_ventilation_included_when_flow_and_humidity_supplied(sample_payload):
    payload = dict(sample_payload, ventilation_lps_per_person=10, infiltration_ach=0.5)
    result = _calculate(payload)
    assert result["ventilation_included"] is True
    keys = {item["key"] for item in result["component_breakdown"]}
    assert "ventilation_infiltration_sensible" in keys
    assert "ventilation_infiltration_latent" in keys


def test_ventilation_omitted_without_humidity(sample_payload):
    payload = dict(sample_payload)
    payload.pop("outdoor_wb_c")
    payload["ventilation_lps_per_person"] = 10
    result = _calculate(payload)
    assert result["ventilation_included"] is False
    assert any("wet-bulb" in note or "humidity" in note for note in result["omissions"])


def test_ventilation_omitted_without_flow(sample_payload):
    result = _calculate(sample_payload)
    assert result["ventilation_included"] is False
    assert any("no outdoor-air" in note for note in result["omissions"])


def test_humidity_ratio_helpers_are_monotonic():
    assert humidity_ratio_from_rh(35, 80) > humidity_ratio_from_rh(35, 40)
    assert humidity_ratio_from_wet_bulb(40, 28) > humidity_ratio_from_wet_bulb(40, 22)
