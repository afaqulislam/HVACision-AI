# Backend production notes

## Run locally (development)

```powershell
cd backend
python -m venv .venv
. .venv/Scripts/Activate.ps1
pip install -r requirements.txt
$env:ALLOW_GUEST="true"   # optional, local demo only
python -m uvicorn app.main:app --reload --port 8000
```

Dev uses `create_all` on a local SQLite file. Do not use this in production.

## Production startup

```bash
export ENVIRONMENT=production
export SECRET_KEY='...32+ chars...'
export DATABASE_URL='postgresql+psycopg2://...'
export CORS_ORIGINS='https://app.example.com'
export TRUSTED_HOSTS='api.example.com'
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2
```

Run the AI worker as a separate process when Redis is configured:

```bash
python -m app.worker
```

## Required production env

- `SECRET_KEY` (32+ chars), `DATABASE_URL` (managed Postgres), `CORS_ORIGINS` (https),
  `TRUSTED_HOSTS`.
- `REDIS_URL` + `AI_JOB_MODE=redis` for async AI explanations and shared rate limits.
- `GOOGLE_API_KEY` only on the server; omit it to run in deterministic-only mode.

## Operational endpoints

- `GET /api/health` – liveness
- `GET /api/readyz` – DB readiness
- `GET /api/metrics` – Prometheus metrics
- `GET /api/system/config` – non-secret runtime/governance state

## Security model

- Passwords: salted PBKDF2-HMAC-SHA256.
- Auth: JWT access/refresh in httpOnly Secure SameSite cookies; Bearer supported for API clients.
- CSRF: cookie-authenticated mutating requests require `X-Requested-With`.
- Tenancy: every project/assessment/report/export query is scoped to the authenticated user.
- AI: key stays server-side; number-grounding guard blocks unsupported numbers.
