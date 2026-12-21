"""Nominal AC capacity guidance derived only from a calculated load."""

from __future__ import annotations

from typing import Any

from . import constants as C


def _round(value: float, digits: int = 2) -> float:
    return round(float(value), digits)


def build_capacity_guidance(total_load_w: float | None, total_load_kw: float | None) -> dict[str, Any]:
    """Select a nominal size from standard steps and explain the choice.

    AC-04.3: an area-only request (no calculated load) must never produce a
    capacity recommendation.
    """
    if total_load_w is None or total_load_kw is None or total_load_w <= 0 or total_load_kw <= 0:
        return {
            "recommended": False,
            "reason": "No calculated cooling load is available; capacity cannot be recommended from room area alone.",
            "method_id": C.METHOD_IDS["capacity"],
        }

    load_kw = float(total_load_kw)
    lower_kw = _round(load_kw)
    upper_kw = _round(load_kw * C.CAPACITY_RANGE_UPPER_FACTOR)
    target_kw = load_kw * (1.0 + C.SIZING_SAFETY_MARGIN)

    selected_tr = None
    for step in C.NOMINAL_CAPACITY_TR_STEPS:
        step_kw = step * (C.W_PER_TR / C.W_PER_KW)
        if step_kw >= target_kw:
            selected_tr = step
            break
    exceeds_catalog = selected_tr is None
    if selected_tr is None:
        selected_tr = C.NOMINAL_CAPACITY_TR_STEPS[-1]

    selected_kw = _round(selected_tr * (C.W_PER_TR / C.W_PER_KW))
    difference_kw = _round(selected_kw - load_kw)
    difference_pct = _round((difference_kw / load_kw) * 100.0, 1)

    flags: list[str] = []
    if selected_kw < load_kw:
        flags.append("possible undersizing")
    if difference_pct > C.OVERSIZING_MARGIN * 100.0:
        flags.append("possible oversizing")
    if exceeds_catalog:
        flags.append("exceeds supported nominal range")

    if exceeds_catalog:
        explanation = (
            f"The calculated total load is {load_kw:.2f} kW. The largest supported nominal "
            f"catalog step is {selected_tr:g} TR ({selected_kw:.2f} kW), which is below the "
            f"load plus a {C.SIZING_SAFETY_MARGIN * 100:.0f}% sizing margin. Use a detailed "
            f"professional sizing for this range."
        )
    else:
        explanation = (
            f"The calculated total load is {load_kw:.2f} kW. A {selected_tr:g} TR "
            f"({selected_kw:.2f} kW) nominal unit is the smallest standard step at or above the "
            f"load plus a {C.SIZING_SAFETY_MARGIN * 100:.0f}% sizing margin. That is "
            f"{difference_kw:.2f} kW ({difference_pct:.1f}%) different from the calculated load."
        )

    return {
        "recommended": True,
        "capacity_range_kw": {"min": lower_kw, "max": upper_kw},
        "capacity_range_tr": {
            "min": _round(lower_kw / (C.W_PER_TR / C.W_PER_KW), 2),
            "max": _round(upper_kw / (C.W_PER_TR / C.W_PER_KW), 2),
        },
        "selected_capacity_tr": selected_tr,
        "selected_capacity_kw": selected_kw,
        "difference_kw": difference_kw,
        "difference_pct": difference_pct,
        "sizing_margin_pct": C.SIZING_SAFETY_MARGIN * 100.0,
        "oversizing_threshold_pct": C.OVERSIZING_MARGIN * 100.0,
        "flags": flags,
        "explanation": explanation,
        "assumptions": [
            "Nominal capacity steps are common split-unit sizes (demonstration values).",
            f"A {C.SIZING_SAFETY_MARGIN * 100:.0f}% sizing margin is applied to the total load.",
            f"A unit more than {C.OVERSIZING_MARGIN * 100:.0f}% above the load is flagged as possible oversizing.",
            "Sizing is based on the calculated load, never on floor area alone.",
        ],
        "method_id": C.METHOD_IDS["capacity"],
    }
