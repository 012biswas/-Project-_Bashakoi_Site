# BashaKoi — BACKEND PLAN (`backend/PLAN.md`)

> **Audience:** a developer or a less capable LLM building the backend step by step.
> **Rule zero:** do exactly what each increment says, in order. Do not invent features, do not re-implement what the database already does (Section 6), do not copy-paste — reuse (Section 1).
> **Companion:** `frontend/PLAN.md` uses the same increment numbers (I0–I12). Backend finishes an increment's endpoints first; the frontend builds on the generated OpenAPI client.

---

## 1. Principles

**The backend owns everything except pixels.** Auth, permissions, validation, search, map data, ML, recommendations, chat encryption, statistics, scheduling, file handling. The frontend only renders what the API returns.

**Conciseness and reuse rules (enforced in review):**

| # | Rule |
|---|------|
| R1 | Every module is exactly `router.py` (HTTP only), `service.py` (logic), `repo.py` (SQL only), `schemas.py` (Pydantic). Add a file only if one of these exceeds ~200 lines. |
| R2 | Simple tables use the generic `Repo` base class (Section 5.3). Hand-written SQL only for joins, PostGIS and aggregates. |
| R3 | **One** filter model (`ListingFilter`) and **one** SQL builder serve: browse search, map markers, saved-search matching, "by ids" fetch, recommendation candidates, comparator, analytics drill-down. Never write a second WHERE-clause builder. |
| R4 | **One** privilege layer (`require(cap)` + `redact()`). Routers never contain `if user.role == ...`. |
| R5 | **One** event bus. Chat, notifications, saved-search alerts, recommendation refresh and auto-moderation are all observers of it. |
| R6 | **One** error type (`AppError`) and **one** DB-error mapper. Routers never catch DB exceptions. |
| R7 | **One** feature pipeline for ML, shared by regression, tree, SVM, clustering and the recommender's behaviour score. |
| R8 | Multi-table writes always run inside `db.tx(user_id)`. |
| R9 | Response DTOs reuse each other (`ListingCard` ⊂ `ListingDetail`). Do not duplicate field lists. |
| R10 | No file > 250 lines, no function > 40 lines, no commented-out code, type hints everywhere. |

---

## 2. Module Map → Backend modules

| Module-map node | Backend package (`app/modules/…`) | Notes |
|---|---|---|
| Landing Page / Login-Sign Up | `auth` | Landing is static (frontend). Backend: signup, login, MFA, EULA, refresh, logout. |
| Privilege Control | `privilege` | Capability model + field redaction. Used by every router. |
| Tenant Dashboard / Host Dashboard | `users` | Profile, settings, tenant preferences, host tenant-criteria, blocks, dashboard summary. |
| Host Dashboard → create listings | `listings` | Property + listing + media + restrictions + availability state. |
| Browse Listings / Hosts / Recommended Tenants | `browse` | Search, details, favorites, saved searches, view events, notifications. |
| Chat Handling (encrypted, observer) | `chat` | Inquiries + encrypted chat + WebSocket. Observer via `core/events.py`. |
| Browse → ratings and reputation | `ratings` | Ratings, evidence, eligibility, reports. |
| Supabase Handler | `supabase_handler` | Single gateway to Postgres, Auth, Storage. |
| ML Algorithms | `ml` | Pipeline, regressors, tree, SVM, clustering, model registry. |
| Recommendation Engine | `recommend` | Best-fit listings, best-fit tenants, expected rent for new listing. |
| Map View | `map` | Marker/GeoJSON/heatmap data. |
| Comparator | `compare` | Generic side-by-side for listings/hosts/tenants. |
| *(not on map, required by FR/NFR)* | `transactions` | Bookings, handover, tenancies (FR-06, rating weights). |
| *(not on map)* | `analytics` | Area stats and rental dashboard (FR-09). |
| *(not on map)* | `admin` | Reports queue, moderation, NID verification, audit, imports (FR-10, NFR-04, NFR-06). |

---

## 3. Repository layout

```
bashakoi/                         # one repo, two independent apps
├─ README.md
├─ docs/                          # shared documentation (NFR-05)
│  ├─ increments/I0-foundation.md … I12-release.md   # one per increment (template in §12)
│  ├─ db.md                       # table-by-table explanation + normalization notes
│  ├─ adr/0001-….md               # architecture decisions
│  └─ api-contract.md             # conventions only; OpenAPI is the source of truth
├─ .github/workflows/ci.yml       # backend: ruff+pytest | frontend: lint+test+build
├─ backend/
│  ├─ PLAN.md
│  ├─ pyproject.toml              # uv or poetry
│  ├─ .env.example
│  ├─ Dockerfile
│  ├─ db/
│  │  ├─ 000_schema.sql           # the supplied schema.sql, UNMODIFIED
│  │  └─ migrations/              # additive only: 001_….sql, 002_….sql
│  ├─ scripts/
│  │  ├─ seed_reference.py        # areas boundaries (GeoJSON), landmarks, EULA v1
│  │  ├─ seed_demo_data.py        # ~500 synthetic Dhaka listings for ML/dev
│  │  ├─ import_batch.py          # CSV of collected listings → data_collection_batches
│  │  └─ train_models.py          # CLI wrapper over ml.trainer
│  ├─ app/
│  │  ├─ main.py                  # create_app(): routers, CORS, error handlers, lifespan(start db, jobs)
│  │  ├─ core/
│  │  │  ├─ config.py             # pydantic-settings Settings
│  │  │  ├─ errors.py             # AppError + subclasses + map_db_error + handlers
│  │  │  ├─ events.py             # EventBus (Observer)
│  │  │  ├─ crypto.py             # AES-GCM encrypt/decrypt with key_version
│  │  │  ├─ deps.py               # current_user, get_db, pagination
│  │  │  ├─ pagination.py         # Page[T], PageParams
│  │  │  └─ sqlbuilder.py         # Sql helper (clauses + $n params)
│  │  ├─ supabase_handler/
│  │  │  ├─ handler.py            # SupabaseHandler: pool, tx(), auth, storage
│  │  │  └─ repo.py               # generic Repo base class
│  │  ├─ modules/
│  │  │  ├─ auth/  privilege/  users/  listings/  browse/  chat/
│  │  │  ├─ ratings/  transactions/  map/  compare/  analytics/  admin/
│  │  │  └─ (each: router.py service.py repo.py schemas.py)
│  │  ├─ ml/
│  │  │  ├─ pipeline.py           # FeaturePipeline (shared)
│  │  │  ├─ base.py               # MLModel ABC
│  │  │  ├─ models.py             # RentRegressor, AssessmentTree, AssessmentSVM, AreaClusterer
│  │  │  ├─ registry.py           # kind → class, load active model, cache
│  │  │  └─ trainer.py            # train all, cross-validate, store in ml_models + Storage
│  │  ├─ recommend/
│  │  │  ├─ scoring.py            # component functions + WEIGHTS
│  │  │  └─ service.py            # refresh_for_tenant / refresh_for_listing / rent_estimate
│  │  └─ jobs/
│  │     └─ __init__.py           # scheduler + job list (one line per job)
│  └─ tests/
│     ├─ conftest.py              # app client, db fixtures, user factories
│     └─ modules/<module>/test_*.py
└─ frontend/ …                    # see frontend/PLAN.md
```

---

## 4. Tech stack

| Concern | Choice |
|---|---|
| Runtime | Python 3.12, FastAPI, Uvicorn |
| Validation / settings | Pydantic v2, pydantic-settings |
| DB access | `asyncpg` pool to the Supabase Postgres connection string (role with RLS bypass). **Not** PostgREST: we need PostGIS, views and SQL functions. |
| Auth + Storage | `supabase` (supabase-py) used **only** for Auth admin/user flows (incl. TOTP MFA) and Storage. |
| JWT verification | `PyJWT`. Verify against the project's JWKS (`{SUPABASE_URL}/auth/v1/.well-known/jwks.json`) or the HS256 secret, depending on how your Supabase project signs tokens — check the dashboard. |
| Crypto | `cryptography` (AES-256-GCM) |
| ML | scikit-learn, numpy, pandas, joblib |
| Scheduler | APScheduler (`AsyncIOScheduler`) started in lifespan |
| Images | Pillow (validate, resize, strip EXIF/GPS) |
| Rate limit | `slowapi` on `/auth/*` only |
| Quality | ruff (lint+format), mypy (loose), pytest, pytest-asyncio, httpx |

`.env.example` keys: `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_KEY`, `SUPABASE_JWT_SECRET` (if HS256), `CHAT_KEYS` (JSON `{"1":"<base64 32 bytes>"}`), `CHAT_ACTIVE_KEY_VERSION`, `CORS_ORIGINS`, `HOLD_HOURS=48`, `SETTLE_DAYS=30`, `FEATURE_BOUNCE_SCORE=false`.

---

## 5. Core building blocks (build in I0, reuse forever)

### 5.1 `SupabaseHandler` (module-map node "Supabase Handler")
```python
class SupabaseHandler:
    async def start(self):   # lifespan
        # statement_cache_size=0 is REQUIRED when using Supabase's transaction pooler (port 6543)
        self.pool = await asyncpg.create_pool(settings.database_url, min_size=2, max_size=10,
                                              statement_cache_size=0, init=_register_json_codecs)
    @asynccontextmanager
    async def tx(self, user_id: UUID | None = None):
        async with self.pool.acquire() as c, c.transaction():
            if user_id:   # makes auth.uid() work inside triggers (listing_state_history.changed_by)
                await c.execute("select set_config('request.jwt.claims', $1, true)",
                                json.dumps({"sub": str(user_id)}))
            yield c
    async def fetch(self, sql, *a): ...   # list[Record]→list[dict]
    async def fetchrow(self, sql, *a): ...
    async def execute(self, sql, *a): ...
    auth: AuthGateway       # sign_up, sign_in, refresh, mfa_enroll/verify, admin_delete
    storage: StorageGateway # upload(bucket, path, bytes, mime), signed_url(path), delete(path)
```
PostGIS gotchas (write once as helpers in `sqlbuilder.py`): never `SELECT` a raw geography column (select `ST_Y/ST_X` or `ST_AsGeoJSON`); insert points with `ST_SetSRID(ST_MakePoint(lng, lat),4326)::geography` (lng first!).

### 5.2 `AppError` + mapper (`core/errors.py`)
`AppError(status, code, message, fields: dict|None)` with subclasses `NotFound, Forbidden, Conflict, Unprocessable`. Response shape for **every** error:
`{"error": {"code": "listing.not_found", "message": "…human readable…", "fields": {"monthly_rent": "must be > 0"}}}`.
`map_db_error(exc)`: `CheckViolation→422`, `UniqueViolation→409`, `ForeignKeyViolation→409`, `RaiseException→422`; use the constraint name to build a friendly message (e.g. `chk_users_phone_bd` → "Enter a valid Bangladeshi mobile number"). One global exception handler calls it. (NFR-03)

### 5.3 Generic `Repo`
```python
class Repo:
    table: str; pk: str = "id"; columns: set[str]         # whitelist from the Pydantic model
    async def get(self, id, c=None): ...
    async def list(self, where: dict | None = None, order: str | None = None, limit=50, c=None): ...
    async def insert(self, data: dict, c=None): ...        # filters keys by `columns`
    async def upsert(self, data: dict, conflict: str, c=None): ...
    async def update(self, id, data: dict, c=None): ...
    async def delete(self, id, c=None): ...
```
Subclass with 3 lines for each simple table (`user_settings`, `favorite_listings`, `user_blocks`, `notifications`, `saved_searches`, `tenant_preferences`, …).

### 5.4 `Sql` builder + `ListingFilter` (rule R3)
```python
class Sql:                       # collects clauses; auto-numbers $1,$2…
    def add(self, clause: str, *vals) -> "Sql": ...   # clause uses {} per value: add("monthly_rent >= {}", 20000)
    def where(self) -> str: ...; params: list
```
`ListingFilter` (Pydantic, used with `Depends()` so it parses query params; stored as JSON in `saved_searches.filters`):

`q, ids[], area_ids[], rent_min, rent_max, type_codes[], bedrooms_min, bathrooms_min, size_min, size_max, furnishing[], amenity_codes[], allow_family, allow_bachelor, allow_couples, allow_students, allow_professionals, allow_pets, allow_children, allow_smoking, gender (male|female), near_lat, near_lng, radius_m, bbox (w,s,e,n), verified_only, min_host_rating, compatible_only (default true when viewer is a tenant), sort (newest|rent_asc|rent_desc|match|distance|rating), page, page_size`.

`listing_query(f: ListingFilter, viewer, select: str) -> (sql, params)`:
* base: `FROM v_available_listings v`, optional `LEFT JOIN recommendations r ON r.listing_id=v.listing_id AND r.tenant_id=$viewer` (gives `match_pct`).
* distance: `ST_DWithin(v.location, ST_SetSRID(ST_MakePoint(lng,lat),4326)::geography, radius)`; `sort=distance` uses `ST_Distance`.
* bbox: `v.location && ST_MakeEnvelope(w,s,e,n,4326)::geography`.
* amenities: `v.property_id IN (SELECT property_id FROM property_amenities pa JOIN amenities a USING(amenity_id) WHERE a.code = ANY($n) GROUP BY property_id HAVING count(*) = $m)`.
* compatibility: `fn_is_compatible($viewer, v.listing_id)` **appended last** so cheap filters prune first.
* the same function takes a different `select` string: card columns, marker columns (`listing_id, latitude, longitude, monthly_rent, host_rating, property_type`), `count(*)`, or `monthly_rent` aggregates. **No second builder anywhere.**

### 5.5 Event bus (Observer)
```python
class EventBus:
    def subscribe(self, topic: str, fn: Callable[[dict], Awaitable]) -> Callable[[], None]: ...  # returns unsubscribe
    async def publish(self, topic: str, payload: dict) -> None: ...  # awaits observers; one failing observer must not break others
bus = EventBus()   # module-level singleton
```
Topics (constants in `core/events.py`): `chat:{conversation_id}`, `inquiry.created`, `inquiry.responded`, `listing.published`, `listing.state_changed`, `rating.created`, `booking.changed`, `report.created`, `preferences.changed`.
Observers register at startup in each module's `service.py` via `register_observers()` (called from `main.py`). Example: `listing.published` → saved-search matcher, recommendation `refresh_for_listing`, ML feature refresh.

### 5.6 Privilege Control (`modules/privilege`)
```python
class Cap(StrEnum):  LISTING_CREATE="listing.create"; LISTING_BROWSE="listing.browse"; TENANT_BROWSE="tenant.browse"
                     INQUIRY_SEND="inquiry.send"; RATE="rating.create"; ADMIN="admin.*"; …
ROLE_CAPS = {"tenant": {...}, "host": {...}, "admin": {...}}      # single table; /me returns it
def require(cap: Cap): ...                       # FastAPI dependency factory → 403 AppError("auth.forbidden")
def redact(kind: str, row: dict, viewer, tier: Tier) -> dict:   # drops fields not in FIELDS[kind][tier]
```
`current_user` (in `core/deps.py`): verify JWT → load `users` row (30 s in-memory cache) → reject `account_status` in (`suspended`,`blacklisted`,`removed`) with `auth.account_blocked`.

**Visibility tiers for people** (the "who sees what" of the module map):

| Tier | Who gets it | Fields |
|---|---|---|
| `public` | any signed-in user | `v_public_profiles` (name, avatar, bio, rating, verified) |
| `matched` | host viewing a *recommended tenant* | public + household type, occupation, has_pets/children/smokes, match % |
| `connected` | the two parties of a shared inquiry/conversation | matched + phone, gender, household size |
| `self` / `admin` | owner, admin | everything |

Blocked users (either direction) are invisible to each other in **every** list and detail query (one shared SQL fragment `NOT EXISTS (… user_blocks …)`). `redact()` is applied in services, never in routers.

### 5.7 Pagination
`PageParams(page=1, page_size=20≤50)` → `Page[T]{items,total,page,page_size}`. Use keyset pagination only for chat messages (`before=<message_id>`).

---

## 6. What the database already does — DO NOT re-implement

| DB feature (schema.sql) | Backend must… |
|---|---|
| Trigger `on_auth_user_created` creates `users` + `tenants`/`hosts` + `user_settings` | Pass `role` and `full_name` in Supabase `user_metadata` at signup. Nothing else. |
| `fn_exclusive_listing_state` triggers | Change state by **INSERT into the destination table only** (never DELETE manually). Use `db.tx(user_id)` so `changed_by` is filled. |
| `fn_set_rating_weight`, `fn_refresh_user_reputation` | INSERT into `ratings` with `interaction_level`; weight and `user_reputation` update themselves. |
| `fn_is_compatible(tenant, listing)` | Call it for compatibility (search, reco hard filter). Do not port to Python. |
| `v_available_listings`, `v_public_profiles` | Source for search/map/cards and public profile. |
| `fn_refresh_area_rental_stats`, `fn_refresh_listing_metrics`, `purge_expired_chat_messages` | Call from jobs if `pg_cron` is not enabled; otherwise leave to pg_cron. |
| `set_updated_at`, CHECK constraints, partial unique indexes (one active booking/tenancy per listing, one rating per evidence) | Let them fire; convert violations through `map_db_error`. |
| RLS | Backend connects with a bypass role. RLS is defense-in-depth; **permission checks still live in `privilege`.** |

**Gaps found in the schema (handle via additive migrations in `db/migrations/`):**
1. `001_v_upcoming_listings.sql` — a view with the same columns as `v_available_listings` joined on `upcoming_listings` (+ `expected_available_date`), so "upcoming" browsing reuses the same builder (`source` param).
2. `listing_metrics.experimental_score` has no formula → computed by a job (§10).
3. "Interested tenants" for hosts has no table → derived query over `inquiries ∪ favorite_listings ∪ listing_events` (module `listings`).
4. Areas have no boundaries until `seed_reference.py` loads GeoJSON; until then assign `area_id` by nearest `centroid`/name. Property→area: `ST_Contains(boundary, point)` first, fallback nearest centroid.
5. `property_landmarks` is precomputed → on listing create run one `INSERT … SELECT … FROM landmarks WHERE ST_DWithin(location, $pt, 2000)`.
6. No `notification` channel preference per type → ignore; use `user_settings` flags.

---

## 7. API contract (all under `/api/v1`, JSON, Bearer access token)

Conventions: `snake_case`, UUID ids, money as number (BDT), timestamps ISO-8601 UTC, every list returns `Page[T]`, every error uses the shape in §5.2. OpenAPI must have `operation_id` = `module_action` (e.g. `browse_search_listings`) because the frontend client is generated from it.

### auth
| Method & path | Purpose |
|---|---|
| `GET /eula/current` | Current EULA version + URL |
| `POST /auth/signup` | `{email,password,full_name,role: tenant\|host,eula_version}` → creates user (metadata role), writes `eula_acceptances`, returns session |
| `POST /auth/login` | → `{access_token, expires_in}` + httpOnly `refresh` cookie; or `{mfa_required:true, challenge_id}` |
| `POST /auth/mfa/verify` | `{challenge_id, code}` → session |
| `POST /auth/mfa/enroll` · `DELETE /auth/mfa` | TOTP enrol (returns QR URI) / disable (NFR-02 optional 2FA) |
| `POST /auth/refresh` · `POST /auth/logout` | Rotate/clear cookie |
| `POST /auth/password/reset` | Trigger Supabase reset email |
| `GET /me` | `{user, role, capabilities[], settings, tier-self profile}` — frontend's only source of permission truth |

### users
`GET/PATCH /me/profile` (users + tenant/host subtype fields) · `PATCH /me/settings` (theme, language, notifications) · `GET/PUT /me/preferences` (tenant: prefs + preferred areas/types/amenities in one payload; host: `host_tenant_preferences`) · `GET/POST/DELETE /me/blocks` · `GET /me/dashboard` (role-aware summary: counts, latest inquiries, top recommendations, quick stats) · `GET /users/{id}` (tiered via privilege).

### listings (host)
`GET /me/listings` · `POST /listings` (one payload → property + listing + restrictions (defaults copied from `host_tenant_preferences`) + amenities + landmarks, single tx; starts as draft) · `GET /listings/{id}` · `PATCH /listings/{id}` · `DELETE /listings/{id}` (soft) · `POST /listings/{id}/state` `{to: available|upcoming|occupied, expected_available_date?}` (publish = first INSERT into a state table; emits `listing.published`) · `POST /listings/{id}/media` (multipart, ≤10 images, ≤5 MB each) · `PATCH/DELETE /listings/{id}/media/{media_id}` (cover/order/caption) · `GET /listings/{id}/interested` · `POST /listings/rent-estimate` (ML, §8) · `GET /meta/reference` (types, amenities, areas, landmarks, rating dimensions, cached 1 h).

### browse
`GET /browse/listings` (`ListingFilter` query) · `GET /browse/listings/{id}` (detail; logs `view` event) · `POST /browse/listings/{id}/events` `{type, dwell_seconds}` (backend decides `bounce` if dwell < 5 s) · `GET /browse/hosts` · `GET /browse/hosts/{id}` · `GET /browse/tenants?listing_id=` (host only; = best-fit tenants; tenants get 403 unless feature flag `tenant.browse` is granted) · `GET/PUT/DELETE /me/favorites/{listing_id}` · `GET/POST/PATCH/DELETE /me/saved-searches` · `GET /me/notifications` · `POST /me/notifications/read`.

### chat
`POST /listings/{id}/inquiries` · `GET /me/inquiries` · `POST /inquiries/{id}/respond` `{status, host_response}` · `GET /me/conversations` · `GET /conversations/{id}/messages?before=&limit=` · `POST /conversations/{id}/messages` · `POST /conversations/{id}/read` · `POST /ws/ticket` → `{ticket}` (30 s, single use) · `WS /ws/chat?ticket=…`.

### transactions
`POST /listings/{id}/bookings` (tenant; hold `HOLD_HOURS`) · `PATCH /bookings/{id}` `{action: confirm\|cancel}` · `POST /bookings/{id}/handover` (host: creates tenancy, INSERT into `occupied_listings`) · `POST /tenancies/{id}/end` · `GET /me/bookings` · `GET /me/tenancies`.

### ratings
`GET /ratings/eligibility?ratee_id=&listing_id=` → `{eligible, level, evidence}` · `POST /ratings` `{ratee_id, property_id?, overall_score, comment?, scores:{dimension_code:int}}` (backend picks evidence and `interaction_level` — client never sends them) · `GET /users/{id}/ratings` · `POST /reports` `{target_listing_id\|target_user_id, report_type, description}`.

### map
`GET /map/markers` (`ListingFilter` incl. `bbox`; returns ≤500 minimal points) · `GET /map/areas` (GeoJSON FeatureCollection: boundary + latest stats, for choropleth/area select) · `GET /map/heatmap?metric=density\|rent` → `[{lat,lng,weight}]`. Listing summaries popup = `GET /browse/listings?ids=…` (reuse).

### compare
`POST /compare` `{kind: listing\|host\|tenant, ids: [2..4]}` → `{columns:[{id,title,photo}], rows:[{key,label,values[],best_index?}]}` (generic; the frontend renders rows blindly) · `GET/POST/DELETE /me/comparisons` (optional persistence into `comparison_sets/items`).

### analytics
`GET /analytics/summary` (city-wide) · `GET /analytics/areas?metric=` (latest snapshot per area, ranked) · `GET /analytics/areas/{id}` (+history, type distribution, price range bands) · `GET /analytics/assessment/{listing_id}` (price_assessment, predicted vs actual, percentile, tree explanation text).

### recommend
`GET /recommendations/listings?limit=` (tenant) · `GET /recommendations/tenants?listing_id=` (host; same as browse/tenants — implement once, alias) · `POST /recommendations/refresh` (admin).

### admin (all `Cap.ADMIN`)
`GET /admin/overview` · `GET /admin/users|interactions|transactions` (paged, filters) · `GET /admin/reports` · `PATCH /admin/reports/{id}` · `POST /admin/moderation-actions` · `GET /admin/audit-log` · `GET /admin/verification-requests` · `POST /admin/verification-requests/{id}/decision` · `POST /admin/listings/{id}/verify` · `POST /admin/imports` (CSV → batch) · `POST /admin/ml/train` · `GET /admin/ml/models`.
Host side: `POST /me/verification` (NID upload, §11).

---

## 8. ML and Recommendation design

### 8.1 Shared feature pipeline (`ml/pipeline.py`) — rule R7
Input rows come from `v_available_listings` ⨝ `properties`. Features: `area_id` (one-hot / target-encoded), `property_type`, `bedrooms`, `bathrooms`, `size_sqft`, `floor_number`, `furnishing` (ordinal), `latitude`, `longitude`, amenity multi-hot, landmark counts within 1 km. Target: `log(monthly_rent)`. One `sklearn.ColumnTransformer`, fitted once per training run, saved with the model.

### 8.2 Models (`ml/models.py`) — Strategy pattern
```python
class MLModel(ABC):
    kind: ml_model_kind
    @abstractmethod def fit(self, X, y): ...
    @abstractmethod def predict(self, X): ...
    def save(self) -> bytes: ...   # joblib → Supabase Storage; path in ml_models.artifact_path
    @classmethod def load(cls, blob): ...
```
| Kind | Class | Purpose |
|---|---|---|
| `rent_regression` | `RentRegressor` (Ridge baseline vs GradientBoosting; pick best by 5-fold CV RMSE/R²) | predicted rent, residual-based interval |
| `decision_tree` | `AssessmentTree` (shallow `DecisionTreeClassifier`, `max_depth≈4`) | underpriced / fair / overpriced; `export_text` gives human explanation |
| `svm` | `AssessmentSVM` (`SVC` on scaled features) | same label; compared with tree, higher CV accuracy becomes active |
| `clustering` | `AreaClusterer` (KMeans on scaled features) | `ml_listing_features.cluster_id` (similar-listing groups) |
| `recommender` | *(no sklearn model)* | a row in `ml_models` that versions the weights in `recommend/scoring.py` |

Labels for assessment: `deviation = (rent − predicted)/predicted`; `< −15% → underpriced`, `> +15% → overpriced`, else fair (thresholds in `Settings`).
`trainer.train_all()`: build dataset → fit each → write metrics JSON + artifact → set `is_active` (exactly one active per kind) → recompute `ml_listing_features` for all listings. Needs ≥ ~200 listings; `seed_demo_data.py` generates realistic synthetic data with area-dependent prices so the pipeline works from day one. State clearly in `docs/` that demo data is synthetic.

`ml_listing_features` is a cache: recompute a row only when `listing_updated_at <> listings.updated_at` (job + `listing.published` observer).

### 8.3 Recommendation engine (`recommend/`)
`score(tenant_ctx, listing_row) -> (0..100, breakdown)`; **hard filter first** by `fn_is_compatible`; then weighted sum of 0..1 components (each a 5-line function in `scoring.py`):

```python
WEIGHTS = dict(budget=.25, area=.20, behavior=.15, size=.10, type=.10, amenities=.10, furnishing=.05, reputation=.05)
```
* `budget`: 1 inside range, linear decay to 0 at +30 % over `budget_max`.
* `area`: 1 if in preferred areas, else decays with distance from nearest preferred area centroid.
* `size`/bedrooms: closeness to min bedrooms/size range.
* `behavior`: cosine similarity between the listing's pipeline vector and the weighted mean vector of the tenant's saved (×2), contacted (×3), viewed (×1) listings (from `listing_events`). Cold start (no events): drop the component and renormalise the remaining weights.
* `reputation`: host `weighted_avg` scaled; missing → 0.5.
Store top-N (50) per tenant in `recommendations` with `breakdown` jsonb (UNIQUE on tenant, listing, model → use upsert).

* **Best-fit listings:** `refresh_for_tenant(tenant_id)` (on `preferences.changed`, nightly, and lazily if older than 6 h).
* **Best-fit tenants:** `refresh_for_listing(listing_id)` loops over tenants (with preferences) through the **same** `score()`; response passes through `redact(..., tier=matched)`.
* **Expected value for a new listing:** `rent_estimate(features) -> (estimate, lower, upper)` using active `RentRegressor`; persists a `rent_estimates` row; exposed at `POST /listings/rent-estimate`.
* The search endpoint LEFT JOINs `recommendations` so `sort=match` and `match_pct` come "for free" from the one builder.

---

## 9. Chat design (module map: encrypted chats + observer pattern)

* **Flow:** tenant `POST /listings/{id}/inquiries` → creates `inquiries` row + `chat_conversations` row (unique per tenant/host/listing) → host responds (`inquiry_status`) and/or chats. Both parties can message once the conversation exists. Blocks and account status are checked on every send.
* **Encryption:** `core/crypto.py` — AES-256-GCM, random 12-byte nonce per message, `key_version` from `CHAT_ACTIVE_KEY_VERSION` (old keys stay in `CHAT_KEYS` for decryption → key rotation). DB sees only `ciphertext`, `nonce`, `key_version`. **Be honest in docs:** this is encryption at rest with a server-held key, *not* end-to-end encryption.
* **Observer:** `POST message` → encrypt → insert → `bus.publish(f"chat:{conversation_id}", {...})`. A WebSocket connection subscribes to its conversation topic on connect (via the ticket) and unsubscribes on close. A second observer on the same topic creates a `new_message` notification when the recipient has no live socket. No bespoke hub class.
* **Single-process limitation:** the in-process bus works with one Uvicorn worker. Document it; the bus interface allows swapping in Postgres `LISTEN/NOTIFY` later without changing observers.
* **30-day purge:** done by `purge_expired_chat_messages()`; `chat_conversations.message_count` remains as rating evidence. The messages endpoint returns `[]` plus `purged_before` when history is gone.

---

## 10. Background jobs (`jobs/__init__.py`)

```python
JOBS = [  # (callable, trigger) — one line each
  (expire_listings,        cron("0 2 * * *")),   # last_verified_at>30d → possibly_outdated; expires_at<now or >60d → expired
  (expire_bookings,        interval(minutes=10)),# held & hold_expires_at<now → expired
  (mark_settled_tenancies, cron("0 4 * * *")),   # handover_date + SETTLE_DAYS → tenancies.settled_at
  (refresh_listing_metrics,interval(minutes=30)),# SELECT fn_refresh_listing_metrics()   (skip if pg_cron)
  (refresh_area_stats,     cron("30 3 * * *")),  # SELECT fn_refresh_area_rental_stats() (skip if pg_cron)
  (purge_chat,             cron("0 3 * * *")),   # SELECT purge_expired_chat_messages()  (skip if pg_cron)
  (compute_bounce_scores,  interval(hours=1)),   # only if FEATURE_BOUNCE_SCORE
  (refresh_ml_features,    interval(hours=6)),
  (refresh_recommendations,cron("0 5 * * *")),
  (auto_moderate,          cron("0 6 * * *")),
  (retrain_models,         cron("0 4 * * 0")),   # weekly
  (saved_search_sweep,     interval(hours=1)),   # safety net for the listing.published observer
]
```
* **Bounce score (experimental):** `score = 1 + 4·(1 − (bounce_count + 2)/(view_count + 4))`; shown only when `view_count ≥ 20`; the whole feature is behind `FEATURE_BOUNCE_SCORE` because FR-02 says reaction must be studied first.
* **Auto-moderation ladder (NFR-04):** user/host with `rating_count ≥ 5` and `weighted_avg < 2.0` → `warning`; still low after 30 days → `suspension`; **removal is only proposed** (creates an escalated `reports` row) and needs an admin click. Rationale: NFR-04 also requires human escalation for reports. Auto actions write `moderation_actions` with `admin_id = NULL` and `audit_log`.
* **Saved-search matching:** on `listing.published`, for each `saved_searches` with `notify_on_match`, run `listing_query(ListingFilter(**filters) + ids=[new_id])` (rule R3) → insert `notifications` of type `saved_search_match`.

---

## 11. Security, robustness and responsibility checklist

| Req | Implementation |
|---|---|
| NFR-02 authN/Z | JWT verify, `require(cap)`, ownership checks in services (`fn_owns_listing` style SQL `WHERE host_id = $user`), blocked/suspended rejection, httpOnly refresh cookie (`Secure`, `SameSite=Lax`), CORS allow-list, slowapi on `/auth/*`, optional TOTP MFA |
| NFR-03 robustness | Pydantic validation, `AppError` shape, `map_db_error`, uploads validated (mime sniff, size, count, EXIF stripped), outdated/incomplete listing data returned with `freshness_status` instead of failing |
| NFR-04 integrity | `db.tx()` for all multi-table writes, DB constraints are the final authority, reports go to admin queue, auto-moderation ladder |
| NFR-05 design/docs | module pattern + Strategy (ML), Observer (events/chat), Repository (`Repo`), Facade (`SupabaseHandler`), Factory (`require`, model registry); every increment produces a doc (§12) |
| NFR-06 EULA | Signup requires `eula_version`; middleware-free check in `current_user`: if latest EULA not accepted → `auth.eula_required` (frontend routes to accept page via `POST /eula/accept`) |
| NFR-06 NID | `POST /me/verification` accepts an image to a **private temp bucket** (`nid-temp`), never logged, never in DB. Admin decision endpoint deletes the object in the same call; bucket lifecycle (7 days) is a backstop. Only `verification_requests.status` and `hosts.verification_status` persist. *Legal/privacy review recommended before real use.* |

---

## 12. Incremental development lifecycle (no agile ceremonies — NFR-05)

**Model:** *Incremental.* Each increment is a vertical slice that goes through the same five documented phases, then is frozen and tagged. Later increments never rewrite earlier ones, only extend them (Open/Closed).

**Phases inside every increment (all mandatory):**
1. **Requirements** — list the FR/NFR ids covered (below) into `docs/increments/I{n}-*.md`.
2. **Design** — update `docs/db.md` if tables are touched; write endpoint list + DTOs + sequence notes in the increment doc.
3. **Implementation** — only the files named in the increment.
4. **Verification** — tests listed in the increment, `ruff`, `pytest` green, OpenAPI regenerates cleanly.
5. **Documentation & release** — fill "Results / deviations" in the increment doc, tag `git tag I{n}`.

**Increment doc template** (`docs/increments/I{n}-name.md`): *Goal · FR/NFR covered · Design (endpoints, DTOs, tables touched) · Tests · Results · Deviations from plan · Known limitations.*

**Definition of Done (every increment):** tests pass · no rule R1–R10 violation · OpenAPI published · increment doc complete · frontend plan's matching increment can start from the generated client.

---

### I0 — Foundation
*Covers:* NFR-05, groundwork for NFR-02/03.
**Tasks**
- [ ] Create repo layout (§3), `pyproject.toml`, ruff, pytest config, CI.
- [ ] Apply `schema.sql` to a Supabase project (and a **separate test project / local Supabase**); copy to `db/000_schema.sql`.
- [ ] `core/config.py`, `core/errors.py` (+ handlers), `core/pagination.py`, `core/sqlbuilder.py`, `core/events.py`.
- [ ] `supabase_handler/handler.py` (pool, `tx`, fetch helpers) and `repo.py` (generic `Repo`). Auth/Storage gateways as thin stubs.
- [ ] `main.py` with `/health` and `/health/db` (`select 1`).
- [ ] `scripts/seed_reference.py` (EULA v1, landmarks CSV, areas GeoJSON if available).
- [ ] `tests/conftest.py`: app client + transactional rollback fixture.
**Tests:** `/health/db` ok; `Repo` round-trip on `property_types`; `map_db_error` maps a CHECK violation to 422; `EventBus` isolates a failing observer.
**Exit:** `pytest` green on clean checkout; OpenAPI served at `/docs`.

### I1 — Authentication and Privilege Control (Landing → Login/Sign-up → Privilege)
*Covers:* FR-01, NFR-02, NFR-06 (EULA).
**Tasks**
- [ ] `modules/auth`: signup (role + EULA), login, refresh cookie, logout, MFA enroll/verify/disable, password reset, `GET /eula/current`, `POST /eula/accept`.
- [ ] `core/deps.py: current_user` (JWT verify, status check, EULA check).
- [ ] `modules/privilege`: `Cap`, `ROLE_CAPS`, `require`, `redact`, tier constants; `GET /me`.
- [ ] Rate limit on `/auth/*`.
**Tests:** signup creates `users`+`tenants` rows and `eula_acceptances`; host signup creates `hosts` row; login without MFA; login with MFA requires code; suspended user → `auth.account_blocked`; tenant calling a host-only endpoint → 403; `/me` lists correct capabilities per role.
**Exit:** all later routers can use `Depends(require(Cap.X))`.

### I2 — Profiles, Preferences and Dashboards
*Covers:* FR-01, FR-03 (tenant side restrictions, blocks).
**Tasks**
- [ ] `modules/users`: profile get/patch (merge users + subtype in one DTO), settings, preferences (tenant: prefs + 3 link tables in one tx; host: criteria), blocks, `GET /users/{id}` with tiers, `GET /me/dashboard` (stubs for sections whose modules don't exist yet return empty lists, so frontend layout is final from now).
- [ ] Emit `preferences.changed`.
**Tests:** a user cannot read another user's `self` tier; phone regex error is human readable; preferences replace link rows atomically; block is symmetric in `GET /users/{id}`.

### I3 — Listing Management (Host Dashboard → create listings)
*Covers:* FR-02, FR-03, FR-10 (provenance fields), NFR-03.
**Tasks**
- [ ] `modules/listings` (create/edit/soft-delete, state transitions, media upload with Pillow pipeline, interested-tenants query, `GET /meta/reference`).
- [ ] Area assignment + landmark precompute on create (§6 gaps 4–5).
- [ ] Ownership enforcement in service (host can touch only own properties).
- [ ] `scripts/import_batch.py` + `scripts/seed_demo_data.py` (needed for I4+; creates unclaimed `host_id = NULL` listings with `source_type`, `batch_id`).
- [ ] Migration `001_v_upcoming_listings.sql`.
**Tests:** create → draft (no state row, not in `v_available_listings`); publish → appears; moving available→occupied leaves exactly one state row and two history rows; other host's edit → 403; invalid image → 422; `floor > total_floors` → friendly 422.

### I4 — Browse, Search, Favorites, Saved Searches
*Covers:* FR-02 (indexing), FR-04, MVP "search and filtering".
**Tasks**
- [ ] `ListingFilter`, `listing_query` (§5.4), `modules/browse` (search, detail + view event, hosts list/detail, favorites, saved searches, notifications, events with server-side bounce rule).
- [ ] Saved-search observer on `listing.published`.
- [ ] Run `EXPLAIN ANALYZE` on the 4 slowest filter combinations on seeded data; add missing indexes via migration `002_…` if needed. Record in the increment doc (FR-02 latency requirement).
**Tests:** every filter individually and a combined one ("2-bed family flat < ৳30,000 within 2 km of Mirpur 10"); `compatible_only` removes a pets-disallowed listing for a tenant with pets; blocked host's listing never appears; `ids=` returns exact set; saved search creates a notification when a matching listing is published.

### I5 — Map View
*Covers:* FR-05.
**Tasks**
- [ ] `modules/map`: markers (reuse builder with marker `select` + `bbox`), areas GeoJSON with stats, heatmap points.
- [ ] Cap marker count (500) and return `truncated: true`.
**Tests:** bbox excludes outside points; filters apply identically to `/browse/listings` (same ids for same filter — one parametrised test); GeoJSON validates.

### I6 — Communication: Inquiries, Encrypted Chat, Notifications
*Covers:* FR-06 (inquiry + chat), NFR-02.
**Tasks**
- [ ] `core/crypto.py`; `modules/chat` (inquiries, conversations, messages, read receipts, ws ticket, WebSocket endpoint).
- [ ] Observers: websocket fan-out, `new_message`/`inquiry_*` notifications.
- [ ] `host Dashboard` section "interested tenants" now real.
**Tests:** ciphertext in DB ≠ plaintext and decrypts; key rotation (v1 message readable after active key becomes v2); non-participant cannot read/subscribe; two websocket clients receive each other's message; blocked user cannot send; purge keeps `message_count`.

### I7 — Transactions and Ratings/Reputation/Reports
*Covers:* FR-06 (temporary booking), FR-07, NFR-04.
**Tasks**
- [ ] `modules/transactions` (hold, confirm, cancel, handover → tenancy + `occupied_listings`, end tenancy).
- [ ] `modules/ratings` (eligibility, create with auto evidence + level, list, reports). Level rule: tenancy with `settled_at` → `settled_tenant`; tenancy → `handed_over`; booking → `booked`; conversation/inquiry only → `chat_only`.
- [ ] Jobs: `expire_bookings`, `mark_settled_tenancies`.
**Tests:** second active booking on same listing → 409; handover moves listing to occupied and sets tenancy; rating without evidence → 403 `rating.no_interaction`; weights 0.25/0.5/1.0/1.5 applied; `user_reputation` updates; duplicate rating on same evidence → 409; self-rating blocked.

### I8 — Analytics and ML Algorithms
*Covers:* FR-09, FR-02 (rating by bounce — experimental).
**Tasks**
- [ ] `modules/analytics` endpoints over `area_rental_stats` (+ call `fn_refresh_area_rental_stats` once at startup if empty).
- [ ] `ml/pipeline.py`, `base.py`, `models.py`, `registry.py`, `trainer.py`; `scripts/train_models.py`; `ml_models` and `ml_listing_features` writers; `GET /analytics/assessment/{id}`.
- [ ] Jobs: `refresh_ml_features`, `retrain_models`, `compute_bounce_scores`.
**Tests:** pipeline output shape stable between fit/transform; training on seeded data stores metrics and exactly one active model per kind; assessment label thresholds; stats endpoint median equals SQL median for a fixture.

### I9 — Recommendation Engine
*Covers:* FR-11, MVP "basic recommendation engine".
**Tasks**
- [ ] `recommend/scoring.py`, `service.py` (tenant refresh, listing refresh, rent estimate); `GET /recommendations/*`; `POST /listings/rent-estimate`.
- [ ] Observers: `preferences.changed`, `listing.published`; job `refresh_recommendations`.
- [ ] Join `recommendations` into browse (`sort=match`, `match_pct`).
**Tests:** incompatible listing never recommended; closer-to-budget scores higher (pure unit test of `scoring.py`); cold-start renormalisation sums to 1; tenant list for host contains no `connected`-tier fields; estimate interval contains estimate.
**→ Tag `v0.1-mvp`** (I0–I9 + frontend I0–I9 = the MVP of the overview document).

### I10 — Comparator
*Covers:* FR-08.
**Tasks:** `modules/compare` — three small "row providers" (listing/host/tenant) returning `(label, values, best_rule)`; one generic assembler; optional persistence.
**Tests:** 2–4 ids enforced; "best" index correct for rent (lowest) and size (highest); tenant compare passes through privilege tiers.

### I11 — Administration, Moderation, Verification
*Covers:* FR-07 (warn/blacklist), FR-10, NFR-04, NFR-06.
**Tasks:** `modules/admin` (overview counts, users/interactions/transactions tables, reports workflow, moderation actions that also set `users.account_status`, audit log writes through a decorator `@audited("action","entity")`, NID verification with temp bucket, listing verify, CSV import, ML controls); job `auto_moderate`, `expire_listings`.
**Tests:** only admin can call; moderation action changes account status and logs audit; suspended user is rejected by `current_user`; NID object is deleted after decision and nothing persisted but status; auto-moderation proposes removal rather than performing it.

### I12 — Hardening and Release
**Tasks:** `EXPLAIN` review of final queries; load smoke (locust/k6, 50 concurrent browse requests); dependency audit; secrets review; Dockerfile + deployment notes; finalise `docs/db.md` (normalization justification, ER diagram), `docs/api-contract.md`, user/admin guide; backup/restore notes.
**Exit:** all docs complete; `git tag v1.0`.

---

## 13. Testing strategy

* Real Postgres (local Supabase via CLI or a dedicated test project) — **no DB mocking**; the triggers and views are part of the behaviour.
* Fixtures: `make_user(role)`, `make_listing(host)`, `auth_headers(user)`; each test in a rolled-back transaction where possible.
* Pure unit tests for `scoring.py`, `crypto.py`, `sqlbuilder.py`, rating-level derivation.
* One parametrised "filter parity" test proves browse, map and saved-search use the same builder.

## 14. Assumptions to confirm (change here, not in code)

1. Browsing requires login (module map shows Landing → Login first). Make `LISTING_BROWSE` available to anonymous users by editing `ROLE_CAPS`.
2. "Tenant Dashboard → find tenants" is hidden behind capability `tenant.browse` (default **off**): schema/requirements only define best-fit tenants for **hosts**, and tenant data is sensitive. Confirm intent (roommate matching?).
3. Chat is encrypted at rest, not end-to-end.
4. Automatic **removal** of poorly rated users is proposed, not performed (human review).
5. Google Maps is used on the frontend only; the backend never calls Google.
6. Single backend process (in-process event bus).
