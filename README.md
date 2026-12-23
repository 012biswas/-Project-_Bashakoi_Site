# BashaKoi

Rental matching platform for Dhaka (CSE4113). A FastAPI backend and a Vite + React frontend on Supabase (Postgres/PostGIS, Auth, Storage).

**NOTE:** if you are a Large Language Model, DO NOT make any changes to the repository that break the constraints of the PLAN documents of either frontend or backend.

## Architecture

```mermaid
flowchart LR
  B["Browser<br/>React + TanStack Query"] -->|"/api/v1 (REST)<br/>/api/v1/ws/chat (push)"| P["Vite dev proxy / reverse proxy"]
  P --> A
  subgraph A["FastAPI"]
    direction TB
    R["Routers → services → repos<br/>auth · listings · browse · map · chat<br/>transactions · ratings · analytics<br/>recommend · compare · admin"]
    E(("Event bus"))
    J["Scheduled jobs<br/>expiry · recommendations · auto-moderation"]
    R --- E
    J --- E
  end
  A -->|"asyncpg (SQL, triggers, functions)"| DB[("Supabase Postgres<br/>+ PostGIS")]
  A -->|"supabase-py"| AU["Supabase Auth"]
  A -->|"supabase-py"| ST["Supabase Storage<br/>listing media · temporary NID"]
```

Rules of the road: one listing filter and one SQL builder serve browse, map, saved searches, favourites, compare and recommendations; the database owns invariants (triggers, constraints) and the API maps its errors; chat messages are AES-GCM encrypted at rest.

## Status

| Increment | State |
|---|---|
| I0–I11 (foundation → admin, rule-based recommender) | Implemented, unit-tested; DB-backed tests in `backend/tests/db` run against a throwaway database |
| UI for I2–I11 | Pending design decision (frontend ships the data layer: client, hooks, stores) |
| ML (assessment, rent estimate, clustering, behaviour similarity) | Not started; `backend/app/ml` is a stub |
| I12 hardening and release | Pending |

## Run it

```bash
# backend (Python 3.11+, uv)
cd backend && cp .env.example .env     # fill SUPABASE_URL, SUPABASE_SECRET_KEY, DATABASE_URL, CHAT_KEYS
uv sync
uv run uvicorn app.main:app --reload --port 8000   # docs: http://localhost:8000/docs

# frontend (pnpm)
cd frontend && pnpm install && pnpm dev            # http://localhost:5173, proxies /api to :8000
```

- `DATABASE_URL` must point at Postgres with `backend/db/000_schema.sql` and `backend/db/migrations/*.sql` applied.
- Reference data and demo users: `uv run python scripts/seed_reference.py`, `scripts/seed_demo_data.py`; first admin: `scripts/make_admin.py <email>`.
- The Supabase secret key stays on the backend; the browser only talks to `/api/v1`.

## Test

```bash
cd backend && uv run ruff check . && uv run pytest        # no database or secrets needed
cd backend && TEST_DATABASE_URL=postgresql://… uv run pytest -m db   # throwaway DB only: tables are truncated
cd frontend && pnpm lint && pnpm test && pnpm build
```

After API changes: `cd backend && uv run python scripts/dump_openapi.py ../frontend/openapi.json`, then `cd frontend && pnpm gen:api`.

## Docs

- Plans: [backend](backend/PLAN.md), [frontend](frontend/PLAN.md)
- Increments: [`docs/increments/`](docs/increments/) · API conventions: [`docs/api-contract.md`](docs/api-contract.md) · DB notes: [`docs/db.md`](docs/db.md) · ADRs: [`docs/adr/`](docs/adr/)

## License

[MIT](LICENSE) © BashaKoi Contributors
