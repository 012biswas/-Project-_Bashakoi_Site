# ADR 0001 — Supabase publishable/secret keys and token checks

## Status

Accepted (I1).

## Context

Supabase now issues a publishable key and a secret key instead of the older anon and service-role pair. The backend plan originally verified access tokens locally (JWKS or `SUPABASE_JWT_SECRET` via PyJWT).

The frontend must not hold a secret. The backend is the only process that creates users and reads Postgres.

## Decision

- Backend environment: `SUPABASE_URL` and `SUPABASE_SECRET_KEY`.
- Frontend environment: `VITE_SUPABASE_URL` and `VITE_SUPABASE_PUBLISHABLE_KEY`, unused by the current UI. Auth stays on `/api/v1/auth/*`.
- The backend checks a bearer token by calling `auth.get_user(token)` with the secret-key client (`asyncio.to_thread` around the sync supabase-py call). No JWT secret is stored.

Signup uses `auth.admin.create_user` with that same secret key, which is what makes email confirmation and `user_metadata` reliable.

## Consequences

- Token checks need a round trip to Supabase Auth. Fine at this size; revisit local JWKS verification if that call shows up in latency.
- Losing the secret key means rotating it in Supabase and in the backend env only. The publishable key can sit in the frontend build later without granting admin auth.
