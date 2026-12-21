"""Equipment-capacity guidance tests (PRD FR-04)."""

from __future__ import annotations

from app.engine import build_capacity_guidance
from app.engine import constants as C


def test_guidance_reports_range_selected_and_difference():
    result = build_capacity_guidance(8619.0, 8.619)
    assert result["recommended"] is True
    assert result["capacity_range_kw"]["min"] == 8.62
    assert result["capacity_range_kw"]["max"] == 9.91
    assert result["selected_capacity_tr"] == 3.0
    assert result["difference_kw"] > 0
    assert result["difference_pct"] > 0
    assert "calculated load" in result["explanation"]


def test_area_only_request_has_no_capacity():
    result = build_capacity_guidance(None, None)
    assert result["recommended"] is False
    assert "room area alone" in result["reason"]


def test_undersizing_and_oversizing_flags():
    huge = build_capacity_guidance(30000.0, 30.0)
    assert "possible undersizing" in huge["flags"]
    assert "exceeds supported nominal range" in huge["flags"]
    assert "largest supported nominal catalog step" in huge["explanation"]
    tiny = build_capacity_guidance(200.0, 0.2)
    assert "possible oversizing" in tiny["flags"]


def test_selected_step_is_the_first_above_load_plus_margin():
    # Load 5.0 kW -> target 5.5 kW -> first standard step >= 5.5 kW is 1.75? no:
    # steps are 1,1.5,2,2.5,3 TR => 2 TR (7.034 kW).
    result = build_capacity_guidance(5000.0, 5.0)
    assert result["selected_capacity_tr"] == 2.0
    assert result["sizing_margin_pct"] == C.SIZING_SAFETY_MARGIN * 100
