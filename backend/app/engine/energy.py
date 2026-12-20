"""Deterministic, contributor-ranked energy-efficiency recommendations.

No energy or cost saving figures are produced: the PRD forbids claims that
are not backed by a validated energy model.
"""

from __future__ import annotations

from typing import Any

from . import constants as C

ADVICE: dict[str, tuple[str, str]] = {
    "roof": (
        "Roof insulation and reflective finish",
        "The roof is a leading heat-gain contributor. Improve roof insulation and use a "
        "light-coloured or reflective roof finish to reduce solar heat entering the room.",
    ),
    "walls": (
        "Wall envelope improvement",
        "The walls are a leading heat-gain contributor. Improve wall insulation or use a "
        "lighter exterior finish where the construction allows it.",
    ),
    "window_solar": (
        "Window shading and glazing control",
        "Solar gain through windows is a leading contributor. Add external shading or "
        "blinds and consider glazing with a lower solar heat gain coefficient.",
    ),
    "window_conduction": (
        "Glazing upgrade",
        "Heat conduction through the glazing is a leading contributor. Consider double "
        "glazing or a lower-U window construction.",
    ),
    "equipment": (
        "Efficient equipment and scheduling",
        "Electrical equipment is a leading internal heat source. Use efficient equipment "
        "and run high-heat tasks outside the room's peak cooling period.",
    ),
    "lighting": (
        "Efficient lighting",
        "Lighting is a leading internal heat source. Use efficient fixtures and controls "
        "so lights are on only when the room is occupied.",
    ),
    "people_sensible": (
        "Occupancy and fresh-air management",
        "Occupants are a leading sensible heat source. Review occupancy levels and set "
        "outdoor-air rates to actual need rather than a fixed assumption.",
    ),
    "people_latent": (
        "Moisture management",
        "Occupant moisture is a leading latent load. Control indoor humidity sources and "
        "avoid over-ventilating with humid outdoor air.",
    ),
    "ventilation_infiltration_sensible": (
        "Ventilation and infiltration control",
        "Outdoor air is a leading sensible contributor. Seal uncontrolled leaks and "
        "right-size ventilation; consider heat recovery where practical.",
    ),
    "ventilation_infiltration_latent": (
        "Humidity-aware ventilation",
        "Outdoor-air moisture is a leading latent contributor. Control infiltration and "
        "consider dehumidification or energy recovery ventilation.",
    ),
}


def build_recommendations(breakdown: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Rank recommendations by each contributor's share of the total load."""
    ranked = sorted(
        breakdown,
        key=lambda item: (float(item.get("total_w", 0.0)), str(item.get("key", ""))),
        reverse=True,
    )
    total = sum(float(item.get("total_w", 0.0)) for item in ranked)
    recommendations: list[dict[str, Any]] = []
    for priority, item in enumerate(ranked, start=1):
        key = str(item.get("key", ""))
        if key not in ADVICE:
            continue
        recommendation_type, description = ADVICE[key]
        contribution = float(item.get("total_w", 0.0))
        share_pct = round((contribution / total) * 100.0, 1) if total > 0 else 0.0
        recommendations.append(
            {
                "recommendation_type": recommendation_type,
                "contributor_key": key,
                "contributor_label": item.get("label", key),
                "contribution_w": round(contribution, 2),
                "contribution_pct": share_pct,
                "description": description,
                "priority": priority,
                "method_id": C.METHOD_IDS["energy"],
            }
        )
    return recommendations
