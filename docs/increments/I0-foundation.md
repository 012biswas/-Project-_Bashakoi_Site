# I0 — Foundation

## Goal

Scaffold monorepo layout, core stubs, `/health` endpoints, frontend shell with providers and a health demo page.

## FR/NFR covered

- NFR-05 (design/docs groundwork)
- Groundwork for NFR-01, NFR-02, NFR-03

## Design

### Backend

- `create_app()` with CORS placeholder, error handlers, lifespan stubs
- `GET /health`, `GET /health/db` (soft-fail without DB)
- Core packages: config, errors, events, pagination, sqlbuilder, deps, crypto
- SupabaseHandler / Repo stubs
- Empty module routers for OpenAPI surface

### Frontend

- Vite + React 18 + TS strict + Tailwind
- Providers, Public/Dashboard layouts, router with `/` and `/health`
- Shared UI / component / hook file stubs
- Feature folders with placeholder pages

## Tests

- Backend: `GET /health` → 200
- Frontend: `tsc --noEmit`; Vitest placeholder

## Results

TODO after verification.

## Deviations from plan

None yet.

## Known limitations

- No live Supabase / DB wiring
- Module routers and feature pages are stubs only
