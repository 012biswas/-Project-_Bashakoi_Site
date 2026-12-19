# I2–I11 — implementation summary

Replaces the earlier core-slice notes. Specs live in `backend/PLAN.md` and `frontend/PLAN.md`; this file records what exists and where it deviates.

## Backend

| Inc | What | Where |
|---|---|---|
| I0 | `Repo` base (column whitelist), `Sql` builder, `map_db_error`, AES-GCM `crypto`, event bus, jobs, `dump_openapi` | `app/core`, `app/supabase_handler`, `app/jobs` |
| I1 | Refresh cookie, MFA (TOTP), EULA gate, rate limit, capability `require()`, tiered `redact()` | `modules/auth`, `modules/privilege` |
| I2 | Profile, settings, tenant/host preferences, blocks, dashboard, tiered public profile | `modules/users` |
| I3 | Listing CRUD, state changes, media (Pillow re-encode, EXIF stripped), interested list, CSV import | `modules/listings` |
| I4 | `ListingFilter` + `listing_query` (single source for all listing queries), favourites, saved searches + matcher, notifications, events (server decides bounces) | `modules/browse` |
| I5 | Markers (≤500, `truncated`), area GeoJSON, heatmap | `modules/map` |
| I6 | Inquiries, AES-GCM chat with key rotation, WS tickets + push, purge handling | `modules/chat` |
| I7 | Bookings, handover → tenancy, ratings with server-derived evidence, reports | `modules/transactions`, `modules/ratings` |
| I8 | SQL-only analytics (summary, ranked areas, area detail, snapshots) | `modules/analytics` |
| I9 | Rule-based recommender (budget, area, size, type, amenities, furnishing, reputation; weights renormalised) | `app/recommend` |
| I10 | `/compare` (2–4 same-kind items) and saved comparisons | `modules/compare` |
| I11 | Overview, user/interaction/transaction tables, reports workflow, moderation + audit log, NID verification (temp bucket, deleted after decision), listing verify, auto-moderation (proposes removal only) | `modules/admin` |

## Deviations and gaps

- **ML deferred:** `app/ml/*`, `scripts/train_models.py` untouched; no assessment endpoint, rent estimate, clustering, `retrain_models`, `/admin/ml/*`. The recommender has a `behavior_component=None` seam where the behaviour score plugs in.
- `GET /conversations/{id}/messages` now returns `MessagePage`, not a bare list.
- `scripts/dump_openapi.py` strips the `/api/v1` prefix so generated paths match the client's `baseUrl`.
- Nothing DB- or Supabase-backed has been executed by the author; SQL, PostGIS and trigger interactions are verified only by the `db` tests below.

## Frontend (data layer only, no new UI)

- `src/api/client.ts`: bearer token from memory, single-flight refresh on 401 + one retry, EULA/blocked flags from 403 codes. `src/api/unwrap.ts`: `ApiError` with `code` and `fields`.
- Per-feature `hooks.ts` for every module above; `useUrlFilters`, `useChatSocket` (ticket, backoff reconnect), `compareStore` (2–4, one kind), `applyServerErrors`, `RequireAuth` (login, EULA, capability).
- Existing pages changed only where the API shape forced it (auth responses, chat `items`, media optional).
- The MFA code screen and EULA page need UI; hooks `useVerifyMfa`, `useEula`, `useAcceptEula` are ready.

## Running the DB tests

They are skipped unless `TEST_DATABASE_URL` is set. Use a throwaway database with `000_schema.sql` and `migrations/` applied; teardown truncates tables.

```bash
cd backend
TEST_DATABASE_URL=postgresql://… uv run pytest -m db -x -q
# per module: tests/db/test_listings_db.py, test_browse_db.py, test_chat_db.py,
#             test_transactions_db.py, test_ratings_db.py, test_admin_db.py
```
