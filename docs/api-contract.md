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

Bearer access token. Refresh token as httpOnly cookie (wired in I1).
