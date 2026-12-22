<p align="center">
  <img src="frontend/app/icon.svg" alt="HVACision AI" width="96" />
</p>

<h1 align="center">HVACision AI</h1>

<p align="center">
  <strong>Explainable, agentic AI-powered preliminary HVAC cooling-load decision support.</strong><br/>
  Deterministic engineering calculations. Grounded AI explanations. Traceable reports.
</p>

<p align="center">
  <a href="frontend/"><img src="https://img.shields.io/badge/Frontend-Next.js_15-181A1B?logo=next.js&logoColor=white" alt="Next.js" /></a>
  <a href="backend/"><img src="https://img.shields.io/badge/Backend-FastAPI-1F5C4E?logo=fastapi&logoColor=white" alt="FastAPI" /></a>
  <img src="https://img.shields.io/badge/Engine-Deterministic_Python-3F474A?logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/AI-Grounded_%26_Optional-C47A2C" alt="Grounded AI" />
  <img src="https://img.shields.io/badge/Status-Preliminary_Decision_Support-6F7876" alt="Status" />
</p>

<p align="center">
  <a href="#quick-start-local">Quick Start</a> •
  <a href="#what-hvacision-ai-does">Features</a> •
  <a href="#how-it-works">How It Works</a> •
  <a href="#hackathon--program-background">Hackathon Context</a> •
  <a href="#documentation">Docs</a>
</p>

---

## Overview

**HVACision AI** is a web application for **preliminary single-room HVAC cooling-load assessment**. It helps users estimate sensible, latent, and total cooling load, understand which components drive the result, review capacity guidance, and export a professional report.

The product is built around a simple principle:

> **Numbers come from a deterministic engine. AI only explains the saved result.**

That means the calculation is reproducible and auditable, while AI makes the output easier to understand.

> **Important:** HVACision AI is a preliminary decision-support tool. It is **not** a certified HVAC design tool, does not claim ASHRAE/ACCA compliance, and does not replace a qualified mechanical engineer.

## What HVACision AI Does

- **Preliminary cooling-load estimation** — calculates sensible, latent, and total load for a single room (kW / BTU/h / TR).
- **Transparent load breakdown** — shows component-level contributions (walls, roof, windows/solar, people, lighting, equipment, ventilation/infiltration).
- **Capacity guidance** — recommends a practical capacity range/nominal selection based on calculated load (not area-only rules).
- **Energy-efficiency recommendations** — ranks opportunities by calculated contribution (no fabricated savings claims).
- **AI-assisted validation & explanation** — grounded AI helps validate inputs, explain results, and answer questions over the saved assessment record.
- **Professional exports** — generates PDF and JSON outputs from the same saved record shown in the dashboard.
- **Traceable inputs** — every input carries a source label (user/reference/assumed/measured/calculated).

## How It Works

```text
Room Inputs
   │
   ▼
Input Validation (rules + optional AI assist)
   │
   ▼
Deterministic HVAC Engine (Python)
   ├─ geometry & envelope
   ├─ sensible/latent heat gains
   ├─ total load + conversions
   ├─ capacity guidance
   └─ recommendation ranking
   │
   ▼
Saved Assessment Record
   │
   ├─ Dashboard (charts, cards, breakdown)
   ├─ Grounded AI explanations / Q&A
   └─ PDF / JSON export
```

### Deterministic Calculations vs. AI Assistance

| Layer | Responsibility |
|---|---|
| **Deterministic engineering engine (Python)** | Performs all numeric calculations: geometry, heat gains, psychrometrics, sensible/latent/total load, conversions, capacity logic, and recommendation ranking. |
| **AI agents (optional, grounded)** | Explain saved results, validate inputs, summarize assumptions/limits, and answer user questions. AI **does not** compute or modify load numbers. |

## Product Highlights

| Area | Implementation |
|---|---|
| **FR-01 Project management** | Authenticated users; create/list/open/delete projects with saved assessment history |
| **FR-02 Building & room inputs** | Full SI form; required/range/mixed-unit checks; one source label per value |
| **FR-03 Calculation engine** | Steady-state sensible + latent loads, component breakdown, kW/BTU/h/TR, method IDs, assumptions, omissions |
| **FR-04 Capacity guidance** | Load-based range, selected nominal step, difference in kW/%, undersize/oversize flags; no area-only sizing |
| **FR-05 AI assistant** | Grounded Q&A over saved result; five agent roles; unsupported-number guardrail; async worker mode |
| **FR-06 Energy recommendations** | Contributor-ranked measures, no saving figures |
| **FR-07 PDF + export** | PDF and JSON export from the same saved record as the dashboard |
| **Production controls** | JWT cookie/Bearer auth, per-user ownership, CSRF, rate limiting, security headers, audit log, Alembic, Prometheus metrics, health/readiness, Docker/CI |

## Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | Next.js 15, React, TypeScript, Tailwind CSS, Recharts |
| **Backend** | FastAPI, Pydantic, SQLAlchemy, Alembic |
| **Calculation Engine** | Deterministic Python modules (validation, heat gains, psychrometrics, capacity, recommendations, report) |
| **AI** | Optional Gemini-backed grounded explanations with deterministic fallback |
| **Database** | SQLite (local), PostgreSQL/Neon (production) |
| **Reports** | PDF + JSON export |
| **Deployment** | Vercel (frontend/backend projects), Docker/Compose support |

## Repository Layout

```text
.
├── backend/    # FastAPI app, deterministic engine, AI guardrails, models, tests
├── frontend/   # Next.js + TypeScript + Tailwind dashboard
├── docs/       # Deployment and production notes
└── deploy/     # Docker/production deployment artifacts
```

## Quick Start (Local)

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

API docs: <http://localhost:8000/docs>  
Health: <http://localhost:8000/api/health>

### 2. Frontend

```powershell
cd frontend
npm install
copy .env.example .env.local
npm run dev
```

Open <http://localhost:3000>. Register/sign in, create a project, run the pre-filled Karachi demo room, and download the PDF.

## Without AI Keys

The app works fully without AI credentials.

- Explanations fall back to deterministic, grounded text.
- The UI shows `AI unavailable` when applicable.
- **Numeric results never depend on the AI provider.**

## Production

- Use PostgreSQL (`DATABASE_URL`) and run `alembic upgrade head` before start.
- Set `SECRET_KEY`, HTTPS `CORS_ORIGINS`, `TRUSTED_HOSTS`, and `REDIS_URL`.
- Run the API and `python -m app.worker` as separate processes.
- See [`deploy/docker-compose.yml`](deploy/docker-compose.yml), [`deploy/.env.prod.example`](deploy/.env.prod.example), [`backend/README-production.md`](backend/README-production.md), and [`docs/production-checklist.md`](docs/production-checklist.md).

## Tests

```powershell
cd backend
python -m pytest -q
```

The backend test suite covers geometry, determinism, heat-gain components, psychrometrics, aggregation, conversions, the reference case, invalid-input handling, capacity rules, AI number grounding, auth/tenancy, API workflow, and PDF generation.

## Deployment Notes

- Both apps can be deployed to Vercel as two projects from this repository:
  `Root Directory = frontend` and `Root Directory = backend`. See
  [`docs/vercel-deployment.md`](docs/vercel-deployment.md) for the exact two-project
  setup, environment variables, migrations and serverless limits.
- For durable Redis AI workers, shared rate limits or long provider calls, keep the
  API on a long-lived Python host (Render/Fly/Railway) and point
  `NEXT_PUBLIC_API_URL` at it.
- Keys remain on the server; the browser only calls the FastAPI endpoints.

## Demo Script (PRD section 14)

1. Create project “Karachi Demonstration”.
2. Open it; the room form is pre-filled with 6 m × 4 m × 3 m, 3 occupants,
   4 m² window, 24 °C indoor / 40 °C outdoor / 27 °C wet-bulb.
3. Click **Check inputs only** to show validation, then **Run assessment**.
4. Review breakdown, capacity guidance, energy recommendations and the grounded assistant.
5. Click **Download PDF report** and compare its numbers with the dashboard.

## Hackathon & Program Background

### About the Program

HVACision AI was developed in the context of the **Pak Angels Generative & Agentic AI Training Program** (Cohort 12).

According to Pak Angels' official program page, the training is presented as the **“HEC-NCEAC & PEC Generative & Agentic AI Training Program by Pak Angels”** (sponsored by ULEFUSA), with Cohort 12 listed as closed and Cohort 13 scheduled to start on 21 March 2027. Pak Angels describes the broader skill program as hands-on Generative AI training focused on practical application development, real-world problem solving, and preparing participants to build and compete in an AI-powered economy.

Official program references:
- [Pak Angels — HEC-NCEAC & PEC Generative & Agentic AI Training Program](https://www.pakangels.com/hec-generative-ai-training-program/)
- [Pak Angels — High Value Generative AI Skill Learning Program](https://www.pakangels.com/pak-angel-skill-empowerment/)
- [Pak Angels — AI Hackathons](https://www.pakangels.com/ai-hackathons/)

### About the Midterm Hackathon

The **Cohort 12 Midterm Hackathon** was the project-building context for this application. As communicated in the hackathon/project brief, the hackathon focused on practical **Generative AI and Agentic AI** application development, with team-based project delivery.

**Project brief details (as provided to participating teams):**
- Program: Pak Angels Generative & Agentic AI Training Program, Cohort 12
- Event: Midterm Hackathon
- Official event dates (project brief): **December 18–20, 2026**
- Format: practical project building and team collaboration around applied AI solutions

> Note: The program pages above confirm the Pak Angels Generative & Agentic AI training program and Cohort 12 context. A public Pak Angels event page listing the exact “Cohort 12 Midterm Hackathon” dates was not located during this README update; the dates above are included as project-brief context.

### Organizing and Supporting Organizations

The table below lists organizations mentioned in official Pak Angels program materials and their **verified role as stated by those sources**.

| Organization | Verified role (from official sources) | Source |
|---|---|---|
| **Pak Angels** | Program organizer / program by Pak Angels (training program page states “Organized by: Pak Angels”) | [Training program page](https://www.pakangels.com/hec-generative-ai-training-program/) |
| **HEC (Higher Education Commission)** | Named in the official training program title (“HEC-NCEAC & PEC...”) and referenced in Pak Angels skill-program partnerships context | [Training program page](https://www.pakangels.com/hec-generative-ai-training-program/), [Skill empowerment page](https://www.pakangels.com/pak-angel-skill-empowerment/) |
| **NCEAC (National Computing Education Accreditation Council)** | Named in the official training program title (“HEC-NCEAC & PEC...”) | [Training program page](https://www.pakangels.com/hec-generative-ai-training-program/) |
| **PEC (Pakistan Engineering Council)** | Named in the official training program title; Pak Angels states collaboration with PEC for Generative AI training of engineers | [Training program page](https://www.pakangels.com/hec-generative-ai-training-program/), [Skill empowerment page](https://www.pakangels.com/pak-angel-skill-empowerment/) |
| **iCodeGuru** | Operational collaborator (Pak Angels states “partnered with iCodeGuru and Aspire Pakistan as key operational collaborators”) | [Skill empowerment page](https://www.pakangels.com/pak-angel-skill-empowerment/), [iCodeGuru](https://icode.guru/) |
| **ASPIRE Pakistan** | Operational collaborator (named alongside iCodeGuru as key operational collaborator on Pak Angels skill empowerment page) | [Skill empowerment page](https://www.pakangels.com/pak-angel-skill-empowerment/) |
| **ULEFUSA** | Sponsor (training program page states “Sponsored by ULEFUSA”) | [Training program page](https://www.pakangels.com/hec-generative-ai-training-program/) |

**Additional transparency notes (verified):**
- Pak Angels' skill empowerment page also states: “Sponsorship & Marketing Partnerships: Pak Angels extends gratitude to the PEC, ULEFUSA, HEC, OPEN Global, 4Brothers, and the Engineers for their sponsorship and marketing.” ([source](https://www.pakangels.com/pak-angel-skill-empowerment/))
- This README does **not** claim any organization endorsed, funded, selected, or certified HVACision AI. Organizational roles above are program-level roles from official sources, not project-level endorsements.

### Official References

- Pak Angels: https://www.pakangels.com/
- Pak Angels HEC-NCEAC & PEC Generative & Agentic AI Training Program: https://www.pakangels.com/hec-generative-ai-training-program/
- Pak Angels Skill Empowerment / Generative AI program: https://www.pakangels.com/pak-angel-skill-empowerment/
- Pak Angels AI Hackathons: https://www.pakangels.com/ai-hackathons/
- Pak Angels Events (includes PEC Generative AI training context): https://www.pakangels.com/events/
- iCodeGuru: https://icode.guru/
- iCodeGuru About: https://icode.guru/about/
- Pakistan Engineering Council (PEC): https://www.pec.org.pk/
- Higher Education Commission (HEC): https://www.hec.gov.pk/
- NCEAC (HEC): https://www.hec.gov.pk/english/services/universities/QAA/externalQA/PLA/Pages/By-Accreditation-Councils.aspx

## Our Hackathon Project: HVACision AI

- **Project name:** HVACision AI
- **Hackathon context:** Pak Angels Generative & Agentic AI Training Program — Cohort 12 Midterm Hackathon (project brief context)
- **Project category:** Mechanical Engineering (HVAC & Building Energy Efficiency)
- **Project type:** Agentic AI-powered preliminary HVAC engineering decision-support platform

**Problem being addressed:** Early HVAC sizing decisions are often made with rough rules of thumb, incomplete assumptions, or opaque spreadsheets. HVACision AI makes preliminary cooling-load analysis traceable, explainable, and report-ready.

**What the project delivers:** preliminary cooling-load estimation, AC capacity recommendations, energy-efficiency recommendations, AI-assisted input validation/analysis interpretation, and technical report generation (PDF/JSON).

**Intended use:** preliminary assessment and educational/demo decision support — not certified HVAC design, not a replacement for qualified mechanical engineers, and no compliance claim.

## Documentation

- [`backend/README.md`](backend/README.md) — backend details
- [`backend/docs/method.md`](backend/docs/method.md) — method, assumptions, limits
- [`backend/README-production.md`](backend/README-production.md) — production backend setup
- [`docs/production-checklist.md`](docs/production-checklist.md) — production checklist
- [`docs/vercel-deployment.md`](docs/vercel-deployment.md) — Vercel deployment guide

## Disclaimer

HVACision AI provides **preliminary HVAC decision support** for educational and early-planning use. Results are based on simplified assumptions and documented methods and should be reviewed by a qualified mechanical engineer before real-world design, procurement, or compliance decisions.
