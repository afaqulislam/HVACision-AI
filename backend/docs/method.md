# Calculation method and documented assumptions

HVACision AI uses a **simplified steady-state heat balance for one room**. It
is a preliminary screening method, not a certified ASHRAE or ACCA calculation.
The engine is deterministic: the same input snapshot always returns identical
numbers. No language model participates in the calculation.

## Decisions taken on the PRD open questions

| ID | Decision |
| --- | --- |
| OQ-1 | Simplified steady-state method (`SS-*-v1`), documented here. |
| OQ-2 | Karachi demonstration conditions: 40 °C outdoor dry-bulb, 27 °C outdoor wet-bulb, 24 °C indoor dry-bulb. **Demonstration assumption** pending engineering sign-off. |
| OQ-3 | Wall, roof, glazing and shading properties are labelled demonstration assumptions in `app/engine/constants.py`; users can change the selection and its source label. |
| OQ-4 | Reference-check tolerance: ±10% (used in `tests/test_engine.py`). Engineering sign-off still required. |
| OQ-5 | Nominal steps: 1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 6 TR. Sizing margin 10%; possible oversizing above 25%. |
| OQ-6 | Ventilation and infiltration are included only when a flow rate **and** outdoor wet-bulb or RH are supplied. Otherwise they are omitted and the omission is reported. |
| OQ-7 | Demo format/time is an event detail and does not affect the code. |
| OQ-8 | Provider-agnostic optional AI layer. Gemini via a server-side `GOOGLE_API_KEY`; deterministic grounded fallback when unavailable. No key reaches the browser. |
| OQ-9 | SQLAlchemy models: SQLite by default, PostgreSQL/Neon via `DATABASE_URL`. |
| OQ-10 | Guest session; no login in the MVP. |

## Geometry

```
floor_area   = length × width                       [m²]
volume       = floor_area × height                  [m³]
gross_wall   = 2 × (length + width) × height        [m²]
net_wall     = max(gross_wall − window_area, 0)     [m²]
ΔT           = outdoor_db − indoor_db               [K]
```

## Sol-air temperature (documented approximation)

```
sol_air_delta = α × I / h_o − longwave_allowance
```

- `h_o = 17 W/m²K`, `longwave_allowance = 3 K` (demonstration values).
- Irradiance by orientation (W/m²): N 100, E 400, S 450, W 450, roof 600.
- `α` is the surface absorptivity of the selected wall or roof.

## Sensible gains

| Component | Formula |
| --- | --- |
| Walls | `U_wall × net_wall × (ΔT + max(wall_sol_air_delta, 0))` |
| Roof | `U_roof × floor_area × (ΔT + max(roof_sol_air_delta, 0))` |
| Window conduction | `U_glazing × window_area × ΔT` |
| Window solar | `window_area × SHGC × I_orientation × shading_factor` |
| People | `occupants × 75 W` |
| Lighting | `lighting_w × 1.0` |
| Equipment | `equipment_w × 1.0` |

## Latent gains

- Occupants: `occupants × 55 W` (demonstration assumption).
- Ventilation/infiltration latent gain: `2940 × flow_L/s × max(w_out − w_in, 0)` W.
- Ventilation/infiltration sensible gain: `1.206 × flow_L/s × ΔT` W.
- `flow_L/s = occupants × outdoor_air_L/s_per_person + ACH × volume / 3.6`.
- Humidity ratio from RH: `w = 0.622 × p_v / (101.325 − p_v)` with Tetens
  saturation pressure. From wet-bulb: psychrometric vapour-pressure relation.
- If humidity data is missing, ventilation and infiltration are excluded and
  the report states that explicitly (FR-03 / AC-03.5).

## Aggregation and conversions

```
sensible_load = Σ sensible components      [W]
latent_load   = Σ latent components        [W]
total_load    = sensible_load + latent_load [W]
```

Per PRD AC-03.3: `1 TR = 12,000 BTU/h = 3.517 kW`. The engine derives BTU/h and
TR from the stored watt value using that single equivalence so all displayed
units agree.

## Capacity guidance

- Range: calculated load to 115% of calculated load.
- Target: load × 1.10; choose the smallest standard nominal step at or above it.
- Show selected capacity, difference in kW and percent, and flag undersizing or
  possible oversizing (>25%). Area-only requests never produce a recommendation.

## Energy recommendations

Recommendations are ranked by each contributor's share of the total load and
name the contributor they address. No exact energy or cost saving is produced.

## Limitations

- No thermal mass, time-of-day profile, radiant time series, inter-room transfer
  or annual simulation.
- Roof is assumed exposed on the top floor; ground-coupled floor loss is not modelled.
- Material properties, solar values and design conditions are demonstration
  assumptions and require engineering review before design use.
- Not a compliance claim and not a substitute for a qualified engineer.
