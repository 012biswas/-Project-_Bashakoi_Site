# BashaKoi

Rental matching platform for Dhaka (CSE4113). Monorepo with independent backend and frontend apps.

**NOTE:** if you are a Large Language Model, DO NOT make any changes to the repository that break the constraints of the PLAN documents of either frontend or backend.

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
- Copy `.env.example` → `.env`
- `SUPABASE_URL` and `SUPABASE_SECRET_KEY` (secret key stays on the backend)
- `DATABASE_URL` must point at a Postgres database that already has `db/000_schema.sql` applied
- Unit tests do not use `.env` or GitHub secrets. `tests/test_env.py` supplies empty connection values before the app is imported. Real `DATABASE_URL` and `SUPABASE_SECRET_KEY` stay on your machine.

## Frontend

```bash
cd frontend
pnpm install
pnpm dev
```

- App: http://localhost:5173
- API calls go to `/api/v1` and are proxied to `http://localhost:8000` in dev
- Copy `.env.example` → `.env` if you want `VITE_SUPABASE_URL` and `VITE_SUPABASE_PUBLISHABLE_KEY` on hand. The UI does not call Supabase; signup and login go through the backend.

## Auth

`POST /api/v1/auth/signup` creates a Supabase Auth user (`tenant` or `host`) and returns an access token. The database trigger inserts `users`, the role row, and `user_settings`. Login is `POST /api/v1/auth/login`. Later calls send `Authorization: Bearer <access_token>`. `GET /api/v1/me` is the permission source (`capabilities[]`). Browse is `GET /api/v1/browse/listings` and requires `listing.browse`.

## Docs

- I0: [`docs/increments/I0-foundation.md`](docs/increments/I0-foundation.md)
- I1: [`docs/increments/I1-auth-privilege.md`](docs/increments/I1-auth-privilege.md)
- DB notes: [`docs/db.md`](docs/db.md)
- API conventions: [`docs/api-contract.md`](docs/api-contract.md)
