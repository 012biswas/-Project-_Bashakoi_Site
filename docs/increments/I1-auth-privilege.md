# I1 — Auth, privilege, dashboards, browse

## Goal

Sign up and log in through Supabase Auth, enforce a small capability set, and show a role-labeled dashboard plus a live (unfiltered) browse list. Pages stay placeholder-level so the UI can be replaced later.

## FR/NFR covered

- FR-01 (account creation and role at signup)
- NFR-02 partial (bearer token checked on protected routes; capability gate on browse)

## Design

### Keys

- Backend: `SUPABASE_URL` + `SUPABASE_SECRET_KEY` only.
- Frontend: `VITE_SUPABASE_URL` + `VITE_SUPABASE_PUBLISHABLE_KEY` are reserved. The app does not call Supabase directly; auth goes through `/api/v1/auth/*`.

### Endpoints

| Method & path | Body / query | Response |
|---|---|---|
| `POST /api/v1/auth/signup` | `{email, password, full_name, role: tenant\|host}` | `{access_token, token_type, user}` |
| `POST /api/v1/auth/login` | `{email, password}` | same |
| `GET /api/v1/me` | Bearer token | `user` (`id, role, full_name, email, capabilities[]`) |
| `GET /api/v1/browse/listings` | `page`, `page_size` | `Page` of rows from `v_available_listings` |

`user.capabilities` comes from `ROLE_CAPS`: tenant `listing.browse`; host adds `listing.create`; admin adds `admin.*` plus those two. Browse calls `require(listing.browse)`.

Signup uses `auth.admin.create_user` (email already confirmed) with `user_metadata.role` and `full_name`. Trigger `fn_handle_new_auth_user` inserts `users`, the tenant or host row, and `user_settings`. The handler then signs in and returns the access token.

### Frontend

- Access token and last user persist in `localStorage`. On load, `GET /me` confirms the token.
- `/login` and `/signup` are real forms. After success the app opens `/app/dashboard`.
- One dashboard component; host and tenant see different static placeholder stats.
- Browse renders whatever `/browse/listings` returns. Empty database shows the empty state.

## Tests

- `tests/modules/privilege/test_role_caps.py` — create vs browse caps, no database.
- Existing `GET /health` test still does not need Supabase.

## Results

Implemented in this slice. Live signup still needs a Supabase project with `000_schema.sql` applied and `DATABASE_URL` plus `SUPABASE_SECRET_KEY` set.

## Deviations from plan

- Access tokens are checked with `auth.get_user(token)` on the secret-key client, not local JWT/JWKS verification. See `docs/adr/0001-supabase-key-verification.md`.
- Signup is confirmed immediately via the admin API so the user can sign in without an email round-trip.
- No httpOnly refresh cookie, `/auth/refresh`, MFA, EULA, or auth rate limit yet.
- Browse is an unfiltered read of `v_available_listings`. `ListingFilter` stays in I4.
- `redact()` is still a stub. Dashboards do not call `GET /me/dashboard`.

## Known limitations

- Each authenticated request calls Supabase to validate the token.
- The access token lives in `localStorage` until the refresh-cookie flow exists.
- Admin cannot be chosen at signup (schema trigger only creates tenant or host).
