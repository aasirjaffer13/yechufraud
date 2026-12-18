# Deployment Guide

YechuFraud can be run as a local Docker Compose stack or split between a managed PostgreSQL database, a containerized API, and a static frontend host. This repository has been validated locally without Docker; Docker runtime execution was unavailable in the development environment.

## Deployment topology

```mermaid
flowchart LR
    Browser -->|HTTPS| Frontend[Static React frontend<br/>Nginx or CDN]
    Browser -->|HTTPS JSON| API[FastAPI container]
    API --> DB[(Managed PostgreSQL)]
    API --> Artifacts[Versioned model artifacts]
```

The API must remain the only component with database access. The frontend contains no secrets and communicates with the API using `VITE_API_BASE_URL` at build time.

## Local Docker Compose

### Prerequisites

- Docker Desktop / Docker Engine with Compose v2

### Configure

```powershell
Copy-Item .env.production.example .env.production
```

Edit `.env.production`:

- Replace `POSTGRES_PASSWORD` with a long random value.
- Set `CORS_ORIGINS` to the exact browser origin(s), without trailing slashes.
- Set `PUBLIC_API_URL` to the URL the browser will use for the API.
- Do not commit `.env.production`.

### Build and run

```powershell
docker compose --env-file .env.production up -d --build
docker compose --env-file .env.production ps
```

Services:

- Frontend: <http://localhost:3000>
- API: <http://localhost:8000>
- API docs: <http://localhost:8000/docs>

The API applies Alembic migrations at startup. PostgreSQL data is persisted in the `postgres_data` named volume.

### Verify

```powershell
Invoke-RestMethod http://localhost:8000/health
docker compose --env-file .env.production logs --tail=100 backend
```

### Stop

```powershell
docker compose --env-file .env.production down
```

To remove local database data as well:

```powershell
docker compose --env-file .env.production down -v
```

## Manual non-Docker deployment

1. Provision PostgreSQL and create a least-privilege application database/user.
2. Set environment variables from `.env.example`, using a PostgreSQL `DATABASE_URL` such as:

   ```text
   postgresql+psycopg://USER:PASSWORD@HOST:5432/yechufraud
   ```

3. Install dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

4. Apply migrations:

   ```powershell
   .\.venv\Scripts\python.exe -m alembic upgrade head
   ```

5. Start the API behind TLS/reverse proxy:

   ```powershell
   uvicorn api.main:app --host 0.0.0.0 --port 8000 --proxy-headers
   ```

6. Build the frontend with the public API URL:

   ```powershell
   Set-Location frontend
   $env:VITE_API_BASE_URL="https://api.example.com"
   npm ci
   npm run build
   ```

7. Serve `frontend/dist/` from Nginx, a CDN, or a static host with SPA fallback to `index.html`.

## Environment variables

| Variable | Required | Purpose |
|---|---|---|
| `APP_ENV` | yes in production | `development`, `test`, or `production` |
| `LOG_LEVEL` | no | Structured application log level |
| `DATABASE_URL` | yes | SQLAlchemy PostgreSQL URL (`postgresql+psycopg://...`) |
| `MODEL_ARTIFACT_DIR` | yes | Base artifact directory, usually `models` |
| `MODEL_VERSION` | yes | Version directory, e.g. `1.0.0` or `v1.0.0` |
| `CORS_ORIGINS` | yes | Comma-separated exact browser origins |
| `PREDICTION_THRESHOLD` | no | Override artifact alert threshold |
| `RISK_MEDIUM_THRESHOLD` | no | Override medium-risk boundary |
| `RISK_HIGH_THRESHOLD` | no | Override high-risk boundary |
| `POSTGRES_*` | Compose only | PostgreSQL credentials/database |
| `PUBLIC_API_URL` | Compose frontend build | Public API URL compiled into frontend |

Threshold overrides are optional; artifacts contain the validated defaults. Risk overrides must satisfy `0 <= medium < high <= 1`.

## Database migrations

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic history
```

The application also invokes the same migration chain during startup. SQLite is supported for local development and tests; PostgreSQL is the deployment target.

Schema changes require a new migration under `migrations/versions/`; do not edit an already-applied migration.

## Production checklist

- [ ] Use strong, unique PostgreSQL credentials and a restricted database user.
- [ ] Terminate TLS at a reverse proxy/load balancer and force HTTPS.
- [ ] Restrict `CORS_ORIGINS` to the deployed frontend origin.
- [ ] Add authentication and authorization before exposing prediction or history endpoints.
- [ ] Add rate limiting and request-size limits at the edge.
- [ ] Configure log aggregation; retain request IDs and avoid request bodies.
- [ ] Add database backups and test restore procedures.
- [ ] Set artifact/version retention and immutable deployment storage.
- [ ] Monitor `/health`, prediction latency, error rates, score drift, and fraud prevalence.
- [ ] Build images in CI and scan them for vulnerabilities.
- [ ] Keep `.env.production`, model binaries from untrusted sources, and raw datasets out of Git.
- [ ] Re-run the full offline training workflow before changing model versions.

## Known deployment limitations

- No authentication, rate limiting, or payment-network integration is included.
- No managed cloud deployment is claimed or verified.
- Docker runtime execution was not possible in the local Windows audit environment. Compose YAML is parsed by tests/CI, and CI adds container build checks.
- The model is not calibrated and is not suitable for real authorization decisions.
- The dataset is historical and only about two days long; operational drift monitoring is not implemented.

## CI

`.github/workflows/ci.yml` performs:

- Python compilation
- backend test suite
- frontend unit tests
- TypeScript check and production build
- Compose configuration validation
- backend and frontend container builds

CI results for a specific commit are the source of truth; no deployment success is claimed here.