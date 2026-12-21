# Deploying both apps to Vercel

This repository contains two deployable projects. Create **two Vercel projects from the same Git repository**.

| Vercel project | Root Directory | Framework | Entry point |
| --- | --- | --- | --- |
| `hvacision-web` | `frontend` | Next.js | `npm run build` |
| `hvacision-ai-aui-backend` | `backend` | FastAPI (auto-detected) | `backend/index.py` → `app.main:app` |

Do **not** upload real secrets in `backend/.env`, `backend/.env.example` or `frontend/.env.local`. They are ignored by Git and `.vercelignore`; set every value in the Vercel dashboard.

## 1. Deploy the backend project first

1. Import the repository into Vercel.
2. Set **Root Directory** to `backend`.
3. Framework preset: **Services** (set in the Vercel dashboard). `backend/vercel.json` declares exactly one service, `app`, rooted at `backend/` with the FastAPI preset, and routes every path to it. The entry point is `backend/index.py`; `/api/*` and `/` are handled by the same function. If the project framework is set to **Services**, `vercel.json` must always declare at least one service — removing `services` produces `[MISSING_SERVICES]` and leaves the previous deployment running. Do not recreate a `backend/api/` directory: the file-based Python convention would pick `api/index.py` as the function, bundle only that folder, and fail with `FUNCTION_INVOCATION_FAILED` because the `app` package is outside it.
4. Add these environment variables (Production and Preview as appropriate):

| Variable | Example value | Notes |
| --- | --- | --- |
| `ENVIRONMENT` | `production` | Enables strict prod validation and disables docs. |
| `SECRET_KEY` | 64 random hex characters | Minimum 32 characters. Generate with `openssl rand -hex 32`. |
| `DATABASE_URL` | `postgresql://user:pass@ep-xxx-pooler.<region>.aws.neon.tech/neondb?sslmode=require` | Use the Neon **pooled** URL. The app adds the psycopg2 driver automatically. |
| `CORS_ORIGINS` | `https://hvacision-ai-aui.vercel.app` | Exact frontend origin, https only, no trailing slash. |
| `TRUSTED_HOSTS` | `hvacision-ai-aui-backend.vercel.app` | **Hostname only** — no `https://`, no slash. A scheme here causes every request to be rejected. `*.vercel.app` is allowed automatically on Vercel. |
| `ALLOW_GUEST` | `false` | Required for a real multi-user deployment. |
| `ALLOW_SIGNUP` | `true` | Set `false` for invite-only access. Use exactly `true` or `false` — a placeholder like `true|false` used to crash the function at startup (now degraded with a warning, but fix the dashboard value). |
| `COOKIE_SAMESITE` | leave unset | Production defaults to `none`, which lets httpOnly refresh cookies work across the two Vercel domains. |
| `AI_ENABLED` | `true` | Set `false` to force deterministic-only text. Use exactly `true` or `false`; `true|false` is a placeholder and must not be deployed. |
| `GOOGLE_API_KEY` | server-side key | Use this or `GEMINI_API_KEY`, never both. Never prefix with `NEXT_PUBLIC_`. |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Pinned model. |
| `AI_TIMEOUT_SECONDS` | `8` | Keep the request inside the serverless duration. |
| `AI_MAX_ATTEMPTS` | `1` | Avoid long retry chains inside a function. |
| `REDIS_URL` | leave unset | Setting it in production switches AI jobs to Redis mode, which needs an external worker Vercel cannot run. |
| `AI_JOB_MODE` | `sync` | Explicit, though production defaults to sync when `REDIS_URL` is unset. |
| `RATE_LIMIT_PER_MINUTE` | `60` | Per-function-instance only; add Vercel WAF for real protection. |

5. Run migrations once against `DATABASE_URL` (the serverless app never calls `create_all`):

   ```powershell
   cd backend
   alembic upgrade head
   ```

6. Verify:

   ```text
   https://hvacision-ai-aui-backend.vercel.app/api/health
   https://hvacision-ai-aui-backend.vercel.app/api/readyz
   https://hvacision-ai-aui-backend.vercel.app/api/system/config
   ```

   `readyz` should report `auth: ok`. If it reports `misconfigured (SECRET_KEY missing/too short)`, sessions will break across cold starts.

> **Serverless limits:** rate-limit counters, auth lockout and `/api/metrics` are per function instance. For production-grade shared limits, use Vercel WAF plus an externally hosted worker if durable async AI jobs are required. Cold starts never write a local SQLite file, so a missing `DATABASE_URL` makes `/api/readyz` report the database as unavailable instead of crashing the function.

## 2. Deploy the frontend project

1. Create a second Vercel project from the same repository.
2. Set **Root Directory** to `frontend`.
3. Framework preset: **Next.js**. Build command: `npm run build`.
4. Add these variables **before the first build** because `NEXT_PUBLIC_*` values are inlined at build time:

| Variable | Example value |
| --- | --- |
| `NEXT_PUBLIC_API_URL` | `https://hvacision-ai-aui-backend.vercel.app` |
| `NEXT_PUBLIC_SITE_URL` | `https://hvacision-ai-aui.vercel.app` |

5. Deploy. Metadata, Open Graph URLs, manifest icons and the browser API client will use these values.

## 3. Post-deploy verification

1. Open the frontend URL. Register or sign in.
2. Create a project, open it, click **Check inputs only**, then **Run assessment**.
3. Confirm the report shows the same totals in the hero, chart, capacity card and PDF.
4. Ask the grounded assistant a question. If `AI_ENABLED=false`, the response is labelled deterministic.
5. Download the PDF and the JSON export.
6. Sign out and sign back in to confirm the cross-domain httpOnly refresh cookie works.
7. Check the API `/api/readyz` endpoint after a database cold start.

## 4. Troubleshooting sign-in

- **"Authentication required" immediately after sign-in:** the browser must send credentials across both Vercel domains. The frontend now stores the returned access token for the tab and sends it as a Bearer header, so sign-in no longer depends solely on cookies. For a deployed frontend, confirm `NEXT_PUBLIC_API_URL` is the backend URL and redeploy the frontend (this value is baked in at build time).
- **Sign-in works but a reload logs out:** set `COOKIE_SAMESITE=lax` on the backend when both apps live under the same registrable domain (for example both `*.vercel.app`). `none` is correct when the domains are unrelated.
- **Random logouts after a few minutes:** `SECRET_KEY` must be a fixed 32+ character value in Vercel. A missing key generates an ephemeral one per cold start, invalidating every token.

## 5. Custom domains / TLS

- Add both domains in Vercel and force HTTPS.
- Update `CORS_ORIGINS` to the exact frontend domain.
- Update `TRUSTED_HOSTS` to the exact backend **hostname** (no scheme).
- Update `NEXT_PUBLIC_SITE_URL` to the exact frontend domain, then redeploy the frontend.
- Keep `ALLOW_GUEST=false`, secure cookies and server-only keys.

## 5. When to use a long-lived API host instead

Use Render, Fly.io or Railway with `backend/Dockerfile` if you need durable Redis AI jobs, shared in-process rate limiting, aggregated Prometheus metrics, or long AI calls without serverless timeouts. The frontend on Vercel works unchanged; set `NEXT_PUBLIC_API_URL` to that host and allow its origin in `CORS_ORIGINS`.
