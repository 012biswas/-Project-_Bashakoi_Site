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

Bearer access token on protected routes. Refresh-cookie rotation is not implemented yet; the frontend keeps the access token and re-checks it with `GET /me`.

## Implemented (I1)

- `POST /auth/signup`
- `POST /auth/login`
- `GET /me`
- `GET /browse/listings`

## Implemented (I2 / I3 / I4 / I6 Core Slice)

- `GET/PATCH /me/profile`, `GET/PATCH /me/settings`
- `GET /meta/reference`, `GET /me/listings`, `POST /listings`, `POST /listings/{id}/state`, `POST /listings/{id}/media`
- `GET /browse/listings` (with basic filters), `GET /browse/listings/{id}`
- `POST /listings/{id}/inquiries`, `GET /me/inquiries`, `POST /inquiries/{id}/respond`
- `GET /me/conversations`, `GET/POST /conversations/{id}/messages`
