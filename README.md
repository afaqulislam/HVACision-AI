# HVACision AI

Explainable, AI-assisted **preliminary** HVAC decision-support web application
for a single room. A deterministic Python engine calculates the cooling load;
optional, grounded AI agents only explain the saved result.

> Not a certified HVAC design tool. No ASHRAE/ACCA compliance is claimed.
> Implementation decisions on the PRD open questions are in
> [`backend/docs/method.md`](backend/docs/method.md).

## What is implemented

| Area | Implementation |
| --- | --- |
| FR-01 Project management | Authenticated users; create/list/open/delete projects with saved assessment history |
| FR-02 Building & room inputs | Full SI form; required/range/mixed-unit checks; one source label per value |
| FR-03 Calculation engine | Steady-state sensible + latent loads, component breakdown, kW/BTU/h/TR, method IDs, assumptions, omissions |
| FR-04 Capacity guidance | Load-based range, selected nominal step, difference in kW/%, undersize/oversize flags; no area-only sizing |
| FR-05 AI assistant | Grounded Q&A over saved result; five agent roles; unsupported-number guardrail; async worker mode |
| FR-06 Energy recommendations | Contributor-ranked measures, no saving figures |
| FR-07 PDF + export | 7-section PDF and JSON export from the same saved record as the dashboard |
| Production controls | JWT cookie/Bearer auth, per-user ownership, CSRF, rate limiting, security headers, audit log, Alembic, Prometheus metrics, health/readiness, Docker/CI |

## Repository layout

```
backend/   FastAPI app, deterministic engine, AI guardrails, SQLAlchemy models, tests
frontend/  Next.js + TypeScript + Tailwind + Recharts dashboard
```

## Quick start (local)

### 1. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# for a quick local demo without accounts:
#   $env:ALLOW_GUEST="true"
python -m uvicorn app.main:app --reload --port 8000
```

API docs: <http://localhost:8000/docs>. Health: <http://localhost:8000/api/health>.

### 2. Frontend

```powershell
cd frontend
npm install
copy .env.example .env.local
npm run dev
```

Open <http://localhost:3000>. Register/sign in, create a project, run the
pre-filled Karachi demo room, and download the PDF.

### Without AI keys

The app works fully. Explanations fall back to deterministic, grounded text and
the UI shows `AI unavailable`. Numeric results never depend on the provider.

### Production

- Use PostgreSQL (`DATABASE_URL`) and run `alembic upgrade head` before start.
- Set `SECRET_KEY`, https `CORS_ORIGINS`, `TRUSTED_HOSTS`, `REDIS_URL`.
- Run the API and `python -m app.worker` as separate processes.
- See [`deploy/docker-compose.yml`](deploy/docker-compose.yml), [`deploy/.env.prod.example`](deploy/.env.prod.example), [`backend/README-production.md`](backend/README-production.md), and [`docs/production-checklist.md`](docs/production-checklist.md).

## Tests

```powershell
cd backend
python -m pytest -q
```

46 tests cover geometry, determinism, all heat-gain components, psychrometrics,
aggregation, conversions, the AT-1 reference case, invalid-input cases (M5),
capacity rules, AI number grounding (M8), auth/tenancy, API workflow and PDF
generation.

## Deployment notes

- Both apps can be deployed to Vercel as two projects from this repository:
  `Root Directory = frontend` and `Root Directory = backend`. See
  [`docs/vercel-deployment.md`](docs/vercel-deployment.md) for the exact two-project
  setup, environment variables, migrations and serverless limits.
- For durable Redis AI workers, shared rate limits or long provider calls, keep the
  API on a long-lived Python host (Render/Fly/Railway) and point
  `NEXT_PUBLIC_API_URL` at it.
- Keys remain on the server; the browser only calls the FastAPI endpoints.

## Demo script (PRD section 14)

1. Create project “Karachi Demonstration”.
2. Open it; the room form is pre-filled with 6 m × 4 m × 3 m, 3 occupants,
   4 m² window, 24 °C indoor / 40 °C outdoor / 27 °C wet-bulb.
3. Click **Check inputs only** to show validation, then **Run assessment**.
4. Review breakdown, capacity guidance, energy recommendations and the grounded assistant.
5. Click **Download PDF report** and compare its numbers with the dashboard.
