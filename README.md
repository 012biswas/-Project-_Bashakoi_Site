# BashaKoi

Rental matching platform for Dhaka (CSE4113). Monorepo with independent backend and frontend apps.

## Structure

- [`backend/`](backend/) — FastAPI API ([PLAN](backend/PLAN.md))
- [`frontend/`](frontend/) — Vite + React UI ([PLAN](frontend/PLAN.md))
- [`docs/`](docs/) — shared increment docs, ADRs, DB notes

## Backend

```bash
cd backend
uv sync
uv run uvicorn app.main:app --reload --port 8000
```

- OpenAPI: http://localhost:8000/docs
- Health: http://localhost:8000/health
- Copy `.env.example` → `.env` and fill Supabase / DB values when wiring I0+

## Frontend

```bash
cd frontend
pnpm install
pnpm dev
```

- App: http://localhost:5173
- API calls go to `/api/v1` and are proxied to `http://localhost:8000` in dev

## Docs

- Increment template / I0: [`docs/increments/I0-foundation.md`](docs/increments/I0-foundation.md)
- DB notes: [`docs/db.md`](docs/db.md)
- API conventions: [`docs/api-contract.md`](docs/api-contract.md)
