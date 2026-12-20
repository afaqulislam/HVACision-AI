# MVP metric verification (PRD section 3 / Definition of Done)

Checked on 19 December 2026 against the implementation in this repository.
Run `cd backend && python -m pytest -q` to reproduce the automated checks.

| Metric | Target | Result |
| --- | --- | --- |
| M1 (G1) | Valid single-room cases return sensible, latent and total load | **Pass** — calculation engine tests and API workflow tests return all three values for the demo room and variants |
| M2 (G1) | Reference case within OQ-4 tolerance | **Automated check passes** — hand-calculated Karachi case agrees with the engine within the ±10% tolerance (`tests/test_engine.py::test_reference_case_at_1_within_tolerance`). Written sign-off by the mechanical engineering contributor is still pending (role marked “to be confirmed” in the PRD) |
| M3 (G2) | Every result shows breakdown, method ID and assumptions | **Pass** — checked on the demo room plus validation/ventilation variants; the dashboard, API record and PDF all include them |
| M4 (G3) | Range, selected nominal capacity and difference in kW/% | **Pass** — returned for every calculated load; area-only requests return no capacity |
| M5 (G4) | Invalid inputs flagged before calculation | **Pass** — missing field, negative dimension, window larger than wall, mixed units and wet-bulb above dry-bulb are all flagged by `validate_input` and the API returns 422 without calculating |
| M6 (G5) | Recommendations tied to a contributor, no exact savings | **Pass** — contributor-ranked deterministic recommendations generated for every assessment; descriptions contain no energy/cost figures |
| M7 (G6) | End-to-end project → PDF run | **Pass locally** — HTTP run created a project, ran an assessment, loaded the dashboard (200) and downloaded the PDF (200, 9,227 bytes). Deployed-URL rehearsal is pending hosting accounts |
| M8 (G1/G5) | Zero unsupported numbers in AI text | **Pass** — 10 scripted prompts against the live Gemini provider returned 0 ungrounded numbers; the number guard falls back to deterministic text when a model invents a value |
| M9 (G1) | Calculation under 3 seconds | **Pass** — 10 runs of validation + calculation + capacity + recommendations: max 0.31 ms, mean 0.21 ms |

## Additional checks

- `npm run build` in `frontend/` completes and type-checks successfully.
- PDF contains all seven required sections and its total-load figure matches the dashboard record.
- AI roles use only the server-side key; with `AI_ENABLED=false` the app returns deterministic
  grounded text and numeric results are unchanged.

## Outstanding items that need people/accounts, not code

- Mechanical engineering contributor sign-off on formulas, design conditions and M2 tolerance.
- Final values for OQ-2/OQ-3/OQ-4/OQ-5 from that review (current values are labelled demonstration assumptions).
- Deployment accounts for Vercel, the FastAPI host and Neon/PostgreSQL, plus the official demo URL.
