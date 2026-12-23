# API contract conventions

OpenAPI at `/openapi.json` is the source of truth. This file only records conventions.

## Base

- Prefix: `/api/v1`
- JSON, `snake_case`
- UUID ids
- Money as number (BDT)
- Timestamps ISO-8601 UTC
- Lists return `Page[T]`
- `operation_id` = `module_action` (e.g. `browse_search_listings`)

## Errors

```json
{
  "error": {
    "code": "listing.not_found",
    "message": "Human readable message",
    "fields": { "monthly_rent": "must be > 0" }
  }
}
```

## Auth

- Bearer access token on protected routes (kept in memory by the frontend).
- `POST /auth/refresh` exchanges the httpOnly `refresh` cookie (path `/api/v1/auth`) for a new access token; the client retries a 401 once after refreshing.
- `POST /auth/login` returns `{mfa_required: true, challenge_id}` instead of a session when TOTP is enabled; finish with `POST /auth/mfa/verify`.
- Users who have not accepted the current EULA get `403 auth.eula_required` everywhere except `/me`, `/eula/*`. Suspended or blacklisted users get `403 auth.account_blocked`.
- Auth routes are rate limited (`AUTH_RATE_LIMIT`, default `10/minute`) and answer `429` with the standard error body.

## Pagination and filters

- `Page[T]` = `{items, total, page, page_size}`. Chat messages use cursor paging: `MessagePage` = `{items, has_more, purged_before}` with `before` / `limit`.
- Browse, map markers, favourites, saved searches, compare and recommendations all accept the same filter model (`ListingFilter`; arrays repeat the key: `area_ids=1&area_ids=2`).
- Map markers return at most 500 items and `truncated: true` when more matched.

## Realtime

`POST /ws/ticket {conversation_id}` returns a 30-second single-use ticket; connect to `/api/v1/ws/chat?ticket=…`. The socket is push-only; send messages with `POST /conversations/{id}/messages`.

## Endpoint groups (see `/docs` for shapes)

| Group | Paths |
|---|---|
| Auth, EULA | `/auth/*`, `/eula/*`, `/me` |
| Profile | `/me/profile`, `/me/settings`, `/me/preferences`, `/me/blocks`, `/me/dashboard`, `/users/{id}` |
| Listings | `/meta/reference`, `/me/listings`, `/listings`, `/listings/{id}` (+ `/state`, `/media`, `/interested`) |
| Browse | `/browse/listings`, `/browse/hosts`, `/browse/tenants`, `/me/favorites`, `/me/saved-searches`, `/me/notifications` |
| Map | `/map/markers`, `/map/areas`, `/map/heatmap` |
| Chat | `/listings/{id}/inquiries`, `/me/inquiries`, `/inquiries/{id}/respond`, `/me/conversations`, `/conversations/{id}/…`, `/ws/ticket` |
| Transactions | `/listings/{id}/bookings`, `/bookings/{id}` (+ `/handover`), `/tenancies/{id}/end`, `/me/bookings`, `/me/tenancies` |
| Ratings | `/ratings/eligibility`, `/ratings`, `/users/{id}/ratings`, `/reports` |
| Analytics | `/analytics/summary`, `/analytics/areas`, `/analytics/areas/{id}` |
| Recommendations | `/recommendations/listings`, `/recommendations/tenants`, `/recommendations/refresh` |
| Compare | `/compare`, `/me/comparisons` |
| Admin | `/admin/*`, `/me/verification` |

Not implemented (ML, deferred): `/analytics/assessment`, rent estimate, `/admin/ml/*`.
