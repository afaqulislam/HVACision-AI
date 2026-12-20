# Deploying both apps to Vercel

This repository contains two deployable projects. Create **two Vercel projects from the same Git repository**.

| Vercel project | Root Directory | Framework | Build command | Output |
| --- | --- | --- | --- | --- |
| `hvacision-web` | `frontend` | Next.js | `npm run build` | Next.js on Vercel |
| `hvacision-api` | `backend` | Other / Python | `alembic upgrade head` (set in `backend/vercel.json`) | `api/index.py` ASGI function |

Do **not** upload `backend/.env` or `frontend/.env.local`. They are ignored by Git and `.vercelignore`; set every value in the Vercel dashboard.

## 1. Deploy the API project first

1. Import the repository into Vercel.
2. Set **Root Directory** to `backend`.
3. Framework preset: **Other**. Vercel will detect `backend/vercel.json`, `backend/api/index.py`, `backend/api/runtime.txt` and `backend/api/requirements.txt`.
4. Add these environment variables (Production and Preview as appropriate):

| Variable | Example value | Notes |
| --- | --- | --- |
| `ENVIRONMENT` | `production` | Required. Enables strict prod validation and disables docs. |
| `SECRET_KEY` | 64 random hex characters | Minimum 32 characters. Generate with `openssl rand -hex 32`. |
| `DATABASE_URL` | `postgresql://user:pass@ep-xxx-pooler.<region>.aws.neon.tech/neondb?sslmode=require` | Use the Neon **pooled** URL. The app adds the psycopg2 driver automatically. |
| `CORS_ORIGINS` | `https://hvacision-web.vercel.app` | Exact frontend origin, no trailing slash. Add preview origins if needed. |
| `TRUSTED_HOSTS` | `hvacision-api.vercel.app` | API host only; no scheme. Add your custom API domain when connected. |
| `ALLOW_GUEST` | `false` | Required for a real multi-user deployment. |
| `ALLOW_SIGNUP` | `true` | Set `false` for invite-only access. |
| `COOKIE_SAMESITE` | leave unset | Production defaults to `none`, which lets httpOnly refresh cookies work across the two Vercel domains. |
| `AI_ENABLED` | `true` | Set `false` to force deterministic-only text. |
| `GOOGLE_API_KEY` | server-side key | Use this or `GEMINI_API_KEY`, never both. Never prefix with `NEXT_PUBLIC_`. |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Pinned model. |
| `AI_TIMEOUT_SECONDS` | `8` | Keep the request inside the serverless duration. |
| `AI_MAX_ATTEMPTS` | `1` | Avoid long retry chains inside a function. |
| `REDIS_URL` | leave unset | Setting it in production switches AI jobs to Redis mode, which needs an external worker Vercel cannot run. |
| `AI_JOB_MODE` | `sync` | Explicit, though production defaults to sync when `REDIS_URL` is unset. |
| `RATE_LIMIT_PER_MINUTE` | `60` | Per-function-instance only; add Vercel WAF for real protection. |

5. Deploy. The build command runs `alembic upgrade head` against `DATABASE_URL` before the function is promoted. If your Vercel plan does not execute that build command for Python projects, run it once manually from a machine that has the repository and the same `DATABASE_URL`:

   ```powershell
   cd backend
   alembic upgrade head
   ```

6. Verify:

   ```text
   https://hvacision-api.vercel.app/api/health
   https://hvacision-api.vercel.app/api/readyz
   https://hvacision-api.vercel.app/api/system/config
   ```

> **Plan limit:** AI-backed assessments can issue several sequential provider calls. `backend/vercel.json` requests `maxDuration: 60`, which requires a Vercel plan that allows 60-second functions. On a 10-second Hobby function, set `AI_ENABLED=false`; deterministic explanations still work and all numbers are unchanged.

> **Serverless limits:** rate-limit counters, auth lockout and `/api/metrics` are per function instance. For production-grade shared limits, use Vercel WAF plus an externally hosted worker if durable async AI jobs are required.

## 2. Deploy the frontend project

1. Create a second Vercel project from the same repository.
2. Set **Root Directory** to `frontend`.
3. Framework preset: **Next.js**. Build command: `npm run build`.
4. Add these variables **before the first build** because `NEXT_PUBLIC_*` values are inlined at build time:

| Variable | Example value |
| --- | --- |
| `NEXT_PUBLIC_API_URL` | `https://hvacision-api.vercel.app` |
| `NEXT_PUBLIC_SITE_URL` | `https://hvacision-web.vercel.app` |

5. Deploy. Metadata, Open Graph URLs, manifest icons and the browser API client will use these values.

## 3. Post-deploy verification

1. Open the frontend URL. Register or sign in.
2. Create a project, open it, click **Check inputs only**, then **Run assessment**.
3. Confirm the report shows the same totals in the hero, chart, capacity card and PDF.
4. Ask the grounded assistant a question. If `AI_ENABLED=false`, the response is labelled deterministic.
5. Download the PDF and the JSON export.
6. Sign out and sign back in to confirm the cross-domain httpOnly refresh cookie works.
7. Check the API `/api/readyz` endpoint after a database cold start.

## 4. Custom domains / TLS

- Add both domains in Vercel and force HTTPS.
- Update `CORS_ORIGINS` to the exact frontend domain.
- Update `TRUSTED_HOSTS` to the exact API domain.
- Update `NEXT_PUBLIC_SITE_URL` to the exact frontend domain, then redeploy the frontend.
- Keep `ALLOW_GUEST=false`, secure cookies and server-only keys.

## 5. When to use a long-lived API host instead

Use Render, Fly.io or Railway with `backend/Dockerfile` if you need durable Redis AI jobs, shared in-process rate limiting, aggregated Prometheus metrics, or long AI calls without serverless timeouts. The frontend on Vercel works unchanged; set `NEXT_PUBLIC_API_URL` to that host and allow its origin in `CORS_ORIGINS`.
