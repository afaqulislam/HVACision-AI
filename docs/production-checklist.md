# Production checklist (mechanical / product / release)

This checklist is the handoff record. Items marked **done in code** are
implemented in this repository. Items marked **manual** require a person,
account, licensed data, or deployment decision.

## A. Engineering governance (manual — required before design use)

- [ ] Mechanical engineer reviews `backend/docs/method.md` and signs off the formulas.
- [ ] Replace demonstration U/SHGC/solar/absorptivity values in `backend/app/engine/constants.py` with reviewed, cited values (record edition + table/page).
- [ ] Confirm Karachi design conditions (dry-bulb/wet-bulb, source, percentile) against a licensed weather source (e.g. ASHRAE 169).
- [ ] Confirm reference-check tolerance and pass M2 with signed evidence.
- [ ] Run sensitivity checks (orientation, glazing, shading, occupancy) and record results.
- [ ] Set `ENGINEERING_REVIEWER`, `ENGINEERING_APPROVAL_DATE`, `REFERENCE_SOURCE_VERSION` and flip `REQUIRE_ENGINEERING_APPROVAL=true` in the production env.
- [ ] Keep the preliminary-use disclaimer in UI, PDF and README.

## B. Security & tenancy (done in code)

- [x] Account registration/login with salted PBKDF2 password hashes.
- [x] Signed JWT access/refresh tokens; httpOnly/Secure/SameSite cookies + Bearer for API clients.
- [x] Per-user ownership checks on projects, assessments, reports, exports and AI actions.
- [x] CSRF protection for cookie-authenticated writes (custom header + SameSite=Strict).
- [x] Rate limiting (in-process; Redis-backed when `REDIS_URL` is set).
- [x] Security headers (CSP, HSTS in HTTPS mode, nosniff, frame deny, referrer policy).
- [x] Trusted host + strict CORS configuration; docs disabled in production.
- [x] Audit log for auth, project and assessment actions.
- [x] Input validation with named-field errors; no silent value invention.

## C. Data & reliability (done in code)

- [x] Alembic migrations (`backend/migrations`, revision `0001_initial`).
- [x] PostgreSQL-ready via `DATABASE_URL`; connection `pool_pre_ping`.
- [x] `/api/health` (liveness) and `/api/readyz` (DB readiness).
- [x] JSON access logs with request IDs and Prometheus metrics at `/api/metrics`.
- [x] Deterministic engine committed before AI runs; AI failures never change numbers.
- [x] Redis + worker for async AI explanations (`app/worker.py`); graceful deterministic fallback.

## D. Deployment (code ready, manual execution)

- [x] `backend/Dockerfile`, `frontend/Dockerfile` (standalone Next.js), `deploy/docker-compose.yml`.
- [x] CI workflow (`.github/workflows/ci.yml`) runs backend tests and frontend build.
- [ ] Provision managed PostgreSQL (Neon/RDS/Cloud SQL) with backups + PITR.
- [ ] Provision Redis (managed) for rate limiting and AI jobs.
- [ ] Create a secrets store entry: `SECRET_KEY`, `DATABASE_URL`, `REDIS_URL`, `GOOGLE_API_KEY`.
- [ ] Deploy backend + worker + frontend; terminate TLS (Caddy/Nginx/cloud LB).
- [ ] Set `CORS_ORIGINS`/`TRUSTED_HOSTS`/`NEXT_PUBLIC_API_URL` to real https domains.
- [ ] Run `alembic upgrade head` on deploy (compose already does this).
- [ ] Verify `/api/health`, `/api/readyz`, sign-up/login, assessment, PDF, AI fallback.
- [ ] Configure monitoring/alerts (5xx rate, latency, DB errors, AI failure rate, disk).

## E. AI governance (done in code, manual review)

- [x] Server-side key only; sent via header, never URL/query, never to browser.
- [x] Pinned model (`GEMINI_MODEL`) with timeout and retry/backoff.
- [x] Number-grounding guardrail blocks unsupported numbers (M8 tests).
- [ ] Review prompts for injection resistance on your chosen model before go-live.
- [ ] Set cost/rate budgets in the provider console; rotate keys on a schedule.

## F. Product/legal (manual)

- [ ] Publish Terms of Use and Privacy Policy (data retention, deletion/export path).
- [ ] Confirm data residency/backup region matches your policy.
- [ ] Provide a support/contact path and incident response owner.
- [ ] Rehearse M7 on the deployed URL and record the evidence.
