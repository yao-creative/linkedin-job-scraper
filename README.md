# LinkedIn Job Search Platform

Monorepo for a LinkedIn jobs crawler and enrichment platform with:

- `apps/api`: FastAPI backend, SQLAlchemy models, orchestration adapter, pytest suite
- `apps/web`: React + Vite + Vitest frontend for jobs, DAGs, runs, and alerts
- `docker-compose.yml`: PostgreSQL, Temporal, Temporal UI, API, and web services

## Local development

### API

```bash
cd apps/api
uv sync
uv run uvicorn app.main:app --reload
```

### Web

```bash
cd apps/web
npm install
npm run dev
```

## Environment

The API uses SQLite by default for local/tests and can be pointed at PostgreSQL with `DATABASE_URL`.
Set `WORKFLOW_BACKEND=temporal` to switch from the inline workflow adapter to Temporal-backed orchestration once Temporal workers are configured.

## Key routes

- `POST /api/crawls`
- `GET /api/jobs`
- `POST /api/jobs/{job_id}/runs`
- `GET /api/jobs/{job_id}/runs`
- `GET/POST/PUT /api/dags`
- `POST /api/dags/{dag_id}/publish`
- `GET /api/alerts`
