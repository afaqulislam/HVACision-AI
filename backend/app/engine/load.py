"""Deterministic simplified steady-state cooling-load engine.

Scope: one room, sensible and latent gains, documented formulas, no LLM
dependency. The same input snapshot always produces the same result.
See README / docs/method.md for the method description and limitations.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from . import constants as C
from .validation import ValidatedInputs


@dataclass(frozen=True)
class Component:
    key: str
    label: str
    sensible_w: float = 0.0
    latent_w: float = 0.0
    method_id: str = C.METHOD_IDS["envelope"]

    @property
    def total_w(self) -> float:
        return self.sensible_w + self.latent_w

    def as_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "label": self.label,
            "sensible_w": round(self.sensible_w, 2),
            "latent_w": round(self.latent_w, 2),
            "total_w": round(self.total_w, 2),
            "method_id": self.method_id,
        }


def saturation_pressure_kpa(temperature_c: float) -> float:
    """Tetens equation for saturation vapour pressure of water (kPa)."""
    return 0.61078 * math.exp((17.27 * temperature_c) / (temperature_c + 237.3))


def humidity_ratio_from_rh(temperature_c: float, rh_pct: float) -> float:
    """Humidity ratio (kg water / kg dry air) from dry-bulb temperature and RH."""
    partial_pressure = (rh_pct / 100.0) * saturation_pressure_kpa(temperature_c)
    partial_pressure = min(partial_pressure, C.P_ATM_KPA * 0.99)
    return 0.622 * partial_pressure / (C.P_ATM_KPA - partial_pressure)


def humidity_ratio_from_wet_bulb(dry_bulb_c: float, wet_bulb_c: float) -> float:
    """Humidity ratio from dry-bulb and wet-bulb temperatures (psychrometric relation)."""
    if wet_bulb_c >= dry_bulb_c:
        return humidity_ratio_from_rh(dry_bulb_c, 100.0)
    coefficient = 0.00066 * (1.0 + 0.00115 * wet_bulb_c)
    partial_pressure = saturation_pressure_kpa(wet_bulb_c) - coefficient * C.P_ATM_KPA * (
        dry_bulb_c - wet_bulb_c
    )
    partial_pressure = max(min(partial_pressure, C.P_ATM_KPA * 0.99), 0.01)
    return 0.622 * partial_pressure / (C.P_ATM_KPA - partial_pressure)


def _round(value: float, digits: int = 2) -> float:
    return round(float(value), digits)


def calculate_load(inputs: ValidatedInputs) -> dict[str, Any]:
    """Run the steady-state heat balance and return a serializable result."""
    length = inputs.length_m
    width = inputs.width_m
    height = inputs.height_m

    floor_area_m2 = length * width
    volume_m3 = floor_area_m2 * height
    gross_wall_area_m2 = 2.0 * (length + width) * height
    net_wall_area_m2 = max(gross_wall_area_m2 - inputs.window_area_m2, 0.0)
    delta_t = inputs.outdoor_db_c - inputs.indoor_db_c

    wall = C.WALL_TYPES[inputs.wall_type]
    roof = C.ROOF_TYPES[inputs.roof_type]
    glazing = C.GLAZING_TYPES[inputs.glazing_type]
    shading = C.SHADING_TYPES[inputs.shading_type]
    irradiance = C.SOLAR_IRRADIANCE_W_M2[inputs.orientation]

    wall_sol_air_delta = (
        wall["alpha"] * irradiance / C.EXTERNAL_FILM_W_M2K - C.LONGWAVE_DELTA_K
    )
    roof_sol_air_delta = (
        roof["alpha"] * C.SOLAR_IRRADIANCE_W_M2["ROOF"] / C.EXTERNAL_FILM_W_M2K
        - C.LONGWAVE_DELTA_K
    )

    components: list[Component] = [
        Component(
            key="walls",
            label="Wall heat gain (conduction + solar)",
            sensible_w=wall["u_value"] * net_wall_area_m2 * (delta_t + max(wall_sol_air_delta, 0.0)),
            method_id=C.METHOD_IDS["envelope"],
        ),
        Component(
            key="roof",
            label="Roof heat gain (conduction + solar)",
            sensible_w=roof["u_value"] * floor_area_m2 * (delta_t + max(roof_sol_air_delta, 0.0)),
            method_id=C.METHOD_IDS["envelope"],
        ),
        Component(
            key="window_conduction",
            label="Window conduction",
            sensible_w=glazing["u_value"] * inputs.window_area_m2 * delta_t,
            method_id=C.METHOD_IDS["window"],
        ),
        Component(
            key="window_solar",
            label="Window solar gain",
            sensible_w=inputs.window_area_m2
            * glazing["shgc"]
            * irradiance
            * shading["factor"],
            method_id=C.METHOD_IDS["window"],
        ),
        Component(
            key="people_sensible",
            label="Occupants - sensible",
            sensible_w=inputs.occupants * C.SENSIBLE_GAIN_PER_PERSON_W,
            method_id=C.METHOD_IDS["internal"],
        ),
        Component(
            key="lighting",
            label="Lighting",
            sensible_w=inputs.lighting_w * C.LIGHTING_USAGE_FACTOR,
            method_id=C.METHOD_IDS["internal"],
        ),
        Component(
            key="equipment",
            label="Electrical equipment",
            sensible_w=inputs.equipment_w * C.EQUIPMENT_USAGE_FACTOR,
            method_id=C.METHOD_IDS["internal"],
        ),
        Component(
            key="people_latent",
            label="Occupants - latent",
            latent_w=inputs.occupants * C.LATENT_GAIN_PER_PERSON_W,
            method_id=C.METHOD_IDS["internal"],
        ),
    ]

    omissions: list[str] = []
    has_flow_input = (
        inputs.ventilation_lps_per_person is not None or inputs.infiltration_ach is not None
    )
    has_humidity_input = inputs.outdoor_wb_c is not None or inputs.outdoor_rh_pct is not None
    ventilation_included = False

    if not has_flow_input:
        omissions.append(
            "Ventilation and infiltration omitted: no outdoor-air or infiltration rate supplied."
        )
    elif not has_humidity_input:
        omissions.append(
            "Ventilation and infiltration omitted: outdoor wet-bulb temperature or relative "
            "humidity is required for the documented psychrometric method."
        )
    else:
        ventilation_lps = (inputs.ventilation_lps_per_person or 0.0) * inputs.occupants
        infiltration_lps = (inputs.infiltration_ach or 0.0) * volume_m3 / 3.6
        flow_lps = ventilation_lps + infiltration_lps
        if flow_lps <= 0:
            omissions.append(
                "Ventilation and infiltration omitted: the supplied rates produce no airflow."
            )
        else:
            outdoor_w = (
                humidity_ratio_from_wet_bulb(inputs.outdoor_db_c, inputs.outdoor_wb_c)
                if inputs.outdoor_wb_c is not None
                else humidity_ratio_from_rh(inputs.outdoor_db_c, inputs.outdoor_rh_pct or 50.0)
            )
            indoor_w = humidity_ratio_from_rh(inputs.indoor_db_c, inputs.indoor_rh_pct)
            ventilation_sensible = C.RHO_CP_W_PER_LPS_K * flow_lps * delta_t
            ventilation_latent = C.RHO_HFG_W_PER_LPS_DW * flow_lps * max(outdoor_w - indoor_w, 0.0)
            components.append(
                Component(
                    key="ventilation_infiltration_sensible",
                    label="Ventilation + infiltration - sensible",
                    sensible_w=ventilation_sensible,
                    method_id=C.METHOD_IDS["ventilation"],
                )
            )
            components.append(
                Component(
                    key="ventilation_infiltration_latent",
                    label="Ventilation + infiltration - latent",
                    latent_w=ventilation_latent,
                    method_id=C.METHOD_IDS["ventilation"],
                )
            )
            ventilation_included = True

    sensible_w = _round(sum(c.sensible_w for c in components))
    latent_w = _round(sum(c.latent_w for c in components))
    total_w = _round(sensible_w + latent_w)

    breakdown = [c.as_dict() for c in components]
    breakdown.sort(key=lambda c: (c["total_w"], c["key"]), reverse=True)

    assumptions = [
        "Simplified steady-state heat balance for one room; thermal mass and time-of-day "
        "variation are not modelled (demonstration method).",
        f"Wall/roof U-values, glazing SHGC, shading factors and solar irradiance are "
        f"{C.SOURCE_DEMONSTRATION} values pending engineering review.",
        f"Occupant gains: {C.SENSIBLE_GAIN_PER_PERSON_W:g} W sensible and "
        f"{C.LATENT_GAIN_PER_PERSON_W:g} W latent per person ({C.SOURCE_DEMONSTRATION}).",
        f"Indoor relative humidity of {inputs.indoor_rh_pct:g}% was "
        f"{'supplied' if inputs.sources.get('indoor_rh_pct') == C.SOURCE_USER else 'assumed'}.",
        f"1 refrigeration ton = {C.BTU_PER_TR:g} BTU/h = {C.W_PER_TR / C.W_PER_KW:g} kW.",
        "Roof is treated as exposed to outdoors on the top floor; no ground-coupled floor loss.",
    ]
    assumptions.extend(omissions)

    conversions = {
        "total_kw": _round(total_w / C.W_PER_KW, 3),
        "total_btu_h": _round(total_w * C.BTU_PER_W, 1),
        "total_tr": _round(total_w / C.W_PER_TR, 3),
        "sensible_kw": _round(sensible_w / C.W_PER_KW, 3),
        "latent_kw": _round(latent_w / C.W_PER_KW, 3),
    }

    return {
        "geometry": {
            "floor_area_m2": _round(floor_area_m2),
            "volume_m3": _round(volume_m3),
            "gross_wall_area_m2": _round(gross_wall_area_m2),
            "net_wall_area_m2": _round(net_wall_area_m2),
        },
        "design_conditions": {
            "indoor_db_c": inputs.indoor_db_c,
            "indoor_rh_pct": inputs.indoor_rh_pct,
            "outdoor_db_c": inputs.outdoor_db_c,
            "outdoor_wb_c": inputs.outdoor_wb_c,
            "outdoor_rh_pct": inputs.outdoor_rh_pct,
            "delta_t_k": _round(delta_t),
            "wall_sol_air_delta_k": _round(wall_sol_air_delta),
            "roof_sol_air_delta_k": _round(roof_sol_air_delta),
            "solar_irradiance_w_m2": irradiance,
        },
        "component_breakdown": breakdown,
        "sensible_load_w": sensible_w,
        "latent_load_w": latent_w,
        "total_load_w": total_w,
        "conversions": conversions,
        "method_id": C.METHOD_IDS["aggregation"],
        "method_ids": dict(C.METHOD_IDS),
        "method_limits": list(C.METHOD_LIMITS),
        "assumptions": assumptions,
        "omissions": omissions,
        "ventilation_included": ventilation_included,
    }
