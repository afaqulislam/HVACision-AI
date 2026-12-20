"""Documented constants, reference values and demonstration assumptions.

Every default in this module is labelled with a source. Values marked
``SOURCE_DEMONSTRATION`` are illustrative placeholders that must be replaced
with reviewed engineering data before the result is used for design. The
product never presents them as verified design values.
"""

from __future__ import annotations

SOURCE_USER = "user-provided"
SOURCE_MEASURED = "measured"
SOURCE_REFERENCE = "reference dataset"
SOURCE_ASSUMED = "assumed"
SOURCE_DEMONSTRATION = SOURCE_ASSUMED  # explicit name used by reference values

VALID_SOURCES = {SOURCE_USER, SOURCE_MEASURED, SOURCE_REFERENCE, SOURCE_ASSUMED}

# ---------------------------------------------------------------------------
# Engineering reference register (governance / traceability).
#
# The calculation method is versioned and every numeric default traces to an
# entry here or to SOURCE_DEMONSTRATION. ``REFERENCE_VERSION`` is surfaced in
# the API, UI, PDF and method document so a saved assessment can be traced to
# the exact data set used. A qualified engineer must confirm the tabulated
# values against the licensed editions listed below before design use.
# ---------------------------------------------------------------------------
REFERENCE_VERSION = "HVACISION-REF-2026.1"

REFERENCE_SOURCES = {
    "method": {
        "title": "HVACision simplified steady-state room heat balance (SS-*-v1)",
        "edition": "2026.1",
        "status": "internal method, pending engineering sign-off",
        "note": "Preliminary screening only; not a certified load calculation.",
    },
    "fundamentals": {
        "title": "ASHRAE Handbook — Fundamentals, Heat Transfer and Air Conditioning chapters",
        "edition": "2021",
        "status": "reference for heat-balance and psychrometric relationships",
        "note": "Licensed copy must be consulted for tabulated design values.",
    },
    "weather": {
        "title": "ASHRAE Standard 169, Climatic Data for Building Design Standards",
        "edition": "2020",
        "status": "reference for outdoor design condition methodology",
        "note": "Karachi 0.4% dry-bulb / concurrent wet-bulb values require licensed confirmation.",
    },
    "code": {
        "title": "NEECA Building Energy Code (ECBC) 2023, Pakistan",
        "edition": "2023",
        "status": "reference for Pakistani envelope and glazing practice",
        "note": "Confirm current edition and mandatory status with the local authority.",
    },
    "units": {
        "title": "PRD glossary: 1 TR = 12,000 BTU/h = 3.517 kW",
        "edition": "PRD v1.1",
        "status": "product-defined equivalence",
        "note": "All displayed units derive from the stored watt value using this equivalence.",
    },
}

# ---------------------------------------------------------------------------
# Unit conversions. PRD AC-03.3 / glossary:
#   1 refrigeration ton = 12,000 BTU/h = 3.517 kW
# These three constants are derived from the same equivalence so that kW,
# BTU/h and TR displayed anywhere in the app are mutually consistent.
# ---------------------------------------------------------------------------
W_PER_KW = 1000.0
W_PER_TR = 3517.0
BTU_PER_TR = 12000.0
BTU_PER_W = BTU_PER_TR / W_PER_TR

# Psychrometrics / heat-balance constants (documented demonstration values)
P_ATM_KPA = 101.325
AIR_DENSITY_KG_M3 = 1.2
AIR_CP_J_KGK = 1005.0
RHO_CP_W_PER_LPS_K = AIR_DENSITY_KG_M3 * AIR_CP_J_KGK / 1000.0  # ~1.206
H_FG_J_KG = 2_450_000.0
RHO_HFG_W_PER_LPS_DW = AIR_DENSITY_KG_M3 * H_FG_J_KG / 1000.0  # ~2940
EXTERNAL_FILM_W_M2K = 17.0
LONGWAVE_DELTA_K = 3.0  # net long-wave loss allowance, demonstration assumption

# Solar irradiance on surfaces (W/m2), demonstration assumptions.
SOLAR_IRRADIANCE_W_M2 = {
    "N": 100.0,
    "E": 400.0,
    "S": 450.0,
    "W": 450.0,
    "ROOF": 600.0,
}
ORIENTATIONS = ("N", "E", "S", "W")

# Construction properties. u_value in W/m2K, alpha = solar absorptivity.
WALL_TYPES = {
    "brick_plaster_230": {
        "label": "230 mm brick, plastered both sides",
        "u_value": 2.0,
        "alpha": 0.60,
        "source": SOURCE_DEMONSTRATION,
    },
    "brick_plaster_345": {
        "label": "345 mm brick, plastered both sides",
        "u_value": 1.5,
        "alpha": 0.60,
        "source": SOURCE_DEMONSTRATION,
    },
    "concrete_150": {
        "label": "150 mm plain concrete",
        "u_value": 2.7,
        "alpha": 0.65,
        "source": SOURCE_DEMONSTRATION,
    },
    "insulated_cavity": {
        "label": "Insulated cavity wall (approx. R-1.5 SI)",
        "u_value": 0.55,
        "alpha": 0.40,
        "source": SOURCE_DEMONSTRATION,
    },
}

ROOF_TYPES = {
    "flat_concrete_dark": {
        "label": "Flat concrete roof, dark finish",
        "u_value": 2.5,
        "alpha": 0.85,
        "source": SOURCE_DEMONSTRATION,
    },
    "flat_concrete_light": {
        "label": "Flat concrete roof, light finish",
        "u_value": 2.5,
        "alpha": 0.35,
        "source": SOURCE_DEMONSTRATION,
    },
    "insulated_roof": {
        "label": "Insulated roof (approx. R-2.0 SI)",
        "u_value": 0.50,
        "alpha": 0.40,
        "source": SOURCE_DEMONSTRATION,
    },
}

GLAZING_TYPES = {
    "single_clear": {
        "label": "Single clear glazing",
        "u_value": 5.7,
        "shgc": 0.85,
        "source": SOURCE_DEMONSTRATION,
    },
    "single_tinted": {
        "label": "Single tinted glazing",
        "u_value": 5.7,
        "shgc": 0.55,
        "source": SOURCE_DEMONSTRATION,
    },
    "double_clear": {
        "label": "Double clear glazing",
        "u_value": 2.8,
        "shgc": 0.70,
        "source": SOURCE_DEMONSTRATION,
    },
    "double_low_e": {
        "label": "Double low-E glazing",
        "u_value": 1.8,
        "shgc": 0.40,
        "source": SOURCE_DEMONSTRATION,
    },
}

SHADING_TYPES = {
    "none": {"label": "No shading", "factor": 1.00, "source": SOURCE_DEMONSTRATION},
    "internal_blinds": {
        "label": "Internal blinds / curtains",
        "factor": 0.65,
        "source": SOURCE_DEMONSTRATION,
    },
    "external_overhang": {
        "label": "External overhang",
        "factor": 0.45,
        "source": SOURCE_DEMONSTRATION,
    },
    "external_screen": {
        "label": "External shading screen",
        "factor": 0.25,
        "source": SOURCE_DEMONSTRATION,
    },
}

BUILDING_TYPES = (
    "residential",
    "small_office",
    "classroom",
    "retail",
    "other",
)

# Internal gains per person and usage factors, demonstration assumptions.
SENSIBLE_GAIN_PER_PERSON_W = 75.0
LATENT_GAIN_PER_PERSON_W = 55.0
LIGHTING_USAGE_FACTOR = 1.0
EQUIPMENT_USAGE_FACTOR = 1.0
INDOOR_RH_DEFAULT_PCT = 50.0

# Karachi demonstration design conditions (OQ-2). Labelled as demonstration
# assumption pending sign-off by the mechanical engineering contributor.
KARACHI_DESIGN_CONDITIONS = {
    "outdoor_db_c": 40.0,
    "outdoor_wb_c": 27.0,
    "indoor_db_c": 24.0,
    "source": SOURCE_DEMONSTRATION,
}

# Equipment guidance (OQ-5): common nominal split/tonoage steps and margins.
NOMINAL_CAPACITY_TR_STEPS = (1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0)
SIZING_SAFETY_MARGIN = 0.10
CAPACITY_RANGE_UPPER_FACTOR = 1.15
OVERSIZING_MARGIN = 0.25

# Reference-check tolerance (OQ-4) for AT-1, pending engineering sign-off.
REFERENCE_TOLERANCE = 0.10

METHOD_IDS = {
    "envelope": "SS-UA-SOLAIR-v1",
    "window": "SS-WINDOW-U-SHGC-v1",
    "internal": "SS-INTERNAL-GAINS-v1",
    "ventilation": "SS-VENT-INFIL-PSYCH-v1",
    "aggregation": "SS-TOTAL-SENSIBLE-LATENT-v1",
    "capacity": "NOMINAL-STEP-MARGIN-v1",
    "energy": "CONTRIBUTOR-RANKING-v1",
}

METHOD_LIMITS = (
    "Simplified steady-state heat balance for a single room. No thermal mass, "
    "time-of-day variation, radiant time series, inter-room transfer or annual "
    "simulation. Ventilation and infiltration are included only when flow and "
    "outdoor humidity inputs are supplied. Not a certified ASHRAE/ACCA calculation.",
)
