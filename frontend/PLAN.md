# BashaKoi — FRONTEND PLAN (`frontend/PLAN.md`)

> **Audience:** a developer or a less capable LLM building the frontend step by step.
> **Rule zero:** the frontend is **presentation only**. If you are about to write logic that decides, scores, filters, computes, encrypts or authorises — stop. The backend does it and the API already returns the answer.
> **Companion:** `backend/PLAN.md`. Increment numbers (I0–I12) are identical. Start an increment only after the backend increment with the same number is tagged and the OpenAPI schema is regenerated.

---

## 1. Principles

### 1.1 What the frontend IS
Pages, layouts, forms, tables, cards, charts, a map canvas, theme, language, animations, routing, and thin data-fetching hooks.

### 1.2 What the frontend must NEVER do (reject in review)

| Forbidden | Do instead |
|---|---|
| Filter/sort/paginate lists in JS | Send the filter to the API, render the page returned |
| Compute match %, rating averages, area statistics, price assessment | Render the numbers in the response |
| Decide permissions from `role` strings | Use `capabilities[]` from `GET /me` via `<Can cap="…">` |
| Check tenant/listing compatibility | Backend already hides incompatible listings |
| Encrypt/decrypt chat | Render plaintext the API returns |
| Hand-write API types or URLs | Use the generated client (§5) |
| Talk to Supabase directly | No Supabase SDK in this app at all; auth goes through `/auth/*` |
| Classify "bounce" | Send `dwell_seconds` only |
| Pick `interaction_level` / evidence for ratings | Send the score; backend derives the rest |

### 1.3 Conciseness and reuse rules

| # | Rule |
|---|------|
| F1 | Every feature folder holds only `pages/`, `components/` (feature-specific), and optionally `hooks.ts`. Anything used by 2+ features moves to `shared/`. |
| F2 | **One** `FilterPanel` driven by one `filterConfig`, used by Browse list, Map, Saved-search form and Dashboard quick-search. |
| F3 | **Filters live in the URL query string** (`useUrlFilters`). Same string = shareable link = `saved_searches.filters` = API query. No duplicate state. |
| F4 | **One** `ListingCard` (variants: `grid`, `row`, `compact`, `map-popup`) and **one** `UserCard`. Used in Browse, Favorites, Recommendations, Compare, Host dashboard, Map popup. |
| F5 | **One** `DashboardLayout` fed a per-role nav config → Tenant and Host dashboards are the same component with different config. |
| F6 | **One** `ProfileForm` and **one** `PreferencesForm` renderer driven by field configs (tenant vs host). |
| F7 | **One** generic `CompareTable` driven by the `{columns, rows}` the API returns. |
| F8 | **One** `LoadingBoundary` (skeleton + error + empty states) wraps every data view. No ad-hoc spinners. |
| F9 | Server validation errors (`error.fields`) are mapped onto form fields by one `applyServerErrors(form, error)` helper. Client-side validation is limited to HTML constraints. |
| F10 | No file > 200 lines, no component > 120 lines of JSX, no inline styles, no `any`, no duplicated Tailwind class strings (extract to a `ui/` component or `cva` variant). |

---

## 2. Module Map → Frontend features

| Module-map node | Feature folder (`src/features/…`) | Notes |
|---|---|---|
| Landing Page | `landing` | Static marketing page, CTA → `/signup` |
| Login / Sign Up Page | `auth` | Login, signup (role choice + EULA), MFA step, EULA accept |
| Privilege Control | `shared/auth` | `AuthProvider`, `RequireAuth`, `<Can>`, `useCan()` — consume `/me` only |
| Tenant Dashboard / Host Dashboard | `dashboard` | One layout, role config; profile, preferences, rental analysis link, messages |
| Host: create listings | `listings-manage` | Create/edit wizard, media upload, state changes, rent-estimate helper |
| Browse Listings / Hosts / Recommended Tenants | `browse` | Tabs: Listings · Hosts · Recommended tenants (host only). Details pages. Ratings UI. Favorites, saved searches |
| Chat Handling | `chat` | Inbox, thread, WebSocket hook, inquiry form |
| Recommendation Engine (UI side) | `browse` + `dashboard` | `ScoreBadge` ("93% match"), "Recommended" sort, dashboard widget |
| Map View (optional view from Browse) | `map` | Rendered **inside** Browse via `?view=map` toggle; shares FilterPanel + URL |
| Listing/Host/Tenant Comparator (optional view from Browse) | `compare` | Opened from the Browse "Compare (n)" tray |
| *(analysis — tenant dashboard "rental analysis")* | `analytics` | Area stats, rankings, heatmap |
| *(required by FR/NFR, not on map)* | `ratings`, `bookings`, `admin` | Rating dialog + reputation, booking/handover UI, admin console |

---

## 3. Tech stack

| Concern | Choice |
|---|---|
| Build | Vite, React 18, TypeScript (`strict`), pnpm |
| Routing | React Router v6 (data router, lazy routes) |
| Server state | TanStack Query v5 |
| API client | `openapi-typescript` → `src/api/schema.d.ts`; `openapi-fetch` + `openapi-react-query` |
| UI | Tailwind CSS + shadcn/ui (Radix) + `class-variance-authority`, `lucide-react` |
| Animation | Framer Motion (page transitions, skeleton fade, card hover) |
| Forms | react-hook-form |
| i18n | `react-i18next` (en, bn) |
| Map | `@vis.gl/react-google-maps` (FR-05: Google Maps), `@googlemaps/markerclusterer`, heatmap via deck.gl `HeatmapLayer` through `@deck.gl/google-maps` (Google's own HeatmapLayer is deprecated — verify against current Google docs) |
| Charts | Recharts |
| Small client state | `zustand` — only two stores: `authStore` (access token in memory), `compareStore` (selected ids + kind) |
| Tests | Vitest, React Testing Library, MSW, Playwright (smoke) |
| Quality | ESLint, Prettier, `tsc --noEmit` in CI |

`.env.example`: `VITE_GOOGLE_MAPS_KEY` (restrict by HTTP referrer). API base is `/api/v1`, proxied by Vite (`server.proxy['/api'] → http://localhost:8000`) so cookies are same-origin in dev; production uses a reverse proxy with the same path.

---

## 4. Repository layout (`frontend/`)

```
frontend/
├─ PLAN.md   package.json   vite.config.ts   tailwind.config.ts   tsconfig.json   .env.example
├─ index.html
├─ public/                         # favicon, logo, og image
├─ e2e/                            # Playwright smoke tests
└─ src/
   ├─ main.tsx                     # providers + RouterProvider
   ├─ app/
   │  ├─ router.tsx                # route table (§6)
   │  ├─ providers.tsx             # QueryClient, AuthProvider, ThemeProvider, I18n, Toaster
   │  └─ layouts/ PublicLayout.tsx  DashboardLayout.tsx  nav.config.ts
   ├─ api/
   │  ├─ schema.d.ts               # GENERATED — never edit
   │  ├─ client.ts                 # openapi-fetch instance + auth/refresh/error middleware
   │  └─ hooks.ts                  # $api = createClient(openapi-react-query)
   ├─ shared/
   │  ├─ auth/    AuthProvider.tsx  RequireAuth.tsx  Can.tsx  useCan.ts
   │  ├─ ui/      Button Input Select Checkbox Switch Slider Card Modal Drawer Tabs Badge Skeleton Toast DataTable Pagination EmptyState ErrorState
   │  ├─ components/
   │  │   FilterPanel.tsx  filterConfig.ts  ListingCard.tsx  UserCard.tsx  ScoreBadge.tsx
   │  │   RatingStars.tsx  ReputationBadge.tsx  StatCard.tsx  LoadingBoundary.tsx
   │  │   PageTransition.tsx  ConfirmDialog.tsx  ReportDialog.tsx  CompareTray.tsx  PhotoGallery.tsx
   │  ├─ hooks/   useUrlFilters.ts  useDebounce.ts  useTheme.ts  useMediaQuery.ts  useChatSocket.ts
   │  ├─ lib/     format.ts (৳, sqft, bn digits, dates)  applyServerErrors.ts  cn.ts
   │  └─ i18n/    index.ts  en.json  bn.json
   ├─ features/
   │  ├─ landing/  auth/  dashboard/  listings-manage/  browse/  map/  compare/
   │  ├─ chat/  ratings/  bookings/  analytics/  admin/  notifications/
   │  └─ (each: pages/, components/, hooks.ts)
   └─ styles/ tokens.css  index.css       # CSS variables for light/dark
```

---

## 5. Core building blocks (build in I0–I1, reuse forever)

### 5.1 Generated API client
```json
// package.json scripts
"gen:api": "openapi-typescript http://localhost:8000/openapi.json -o src/api/schema.d.ts"
```
```ts
// api/client.ts
export const client = createClient<paths>({ baseUrl: "/api/v1", credentials: "include" });
client.use({
  onRequest: ({ request }) => { const t = authStore.getState().token; if (t) request.headers.set("Authorization", `Bearer ${t}`); return request; },
  onResponse: async ({ response, request }) => { /* on 401 once: POST /auth/refresh, store token, retry request; else logout */ },
});
export const $api = createFetchClient → createClient(client);   // openapi-react-query: $api.useQuery("get","/me")
```
All data access is `$api.useQuery(...)` / `$api.useMutation(...)`. Because `operationId`s and types are generated, a rename in the backend fails `tsc` immediately.

### 5.2 Auth and privilege (UI side only)
* Access token: **memory only** (`authStore`). Refresh token: httpOnly cookie managed by the backend. On app load call `POST /auth/refresh` then `GET /me`.
* `useCan("listing.create")` reads `me.capabilities`. `<Can cap="…">{children}</Can>` hides UI; `RequireAuth` redirects unauthenticated users to `/login?next=…`; if `/me` or any call returns `auth.eula_required` → `/eula`; `auth.account_blocked` → static "account restricted" page.
* Hiding UI is cosmetics. The backend enforces permissions; never rely on the frontend for security.

### 5.3 `useUrlFilters` (rule F3)
```ts
const { filters, setFilters, reset } = useUrlFilters(listingFilterSchemaKeys);
// filters is a typed object parsed from location.search; setFilters merges, resets page=1, debounces 300 ms.
```
Used identically by Browse list, Map, Saved search editor ("Save this search" posts `filters` as-is).

### 5.4 `FilterPanel` + `filterConfig`
`filterConfig.ts` is an array: `{ key, label, type: 'range'|'select'|'multi'|'toggle'|'location'|'amenities', primary: boolean, options?: from /meta/reference }`. The panel renders `primary` filters always (location, rent range, type, bedrooms) and everything else inside a collapsible **"More filters"** (restrictions, amenities, size, furnishing, verified only…). This satisfies FR-04 "don't overwhelm". On mobile it renders inside a `Drawer`. Adding a filter = one object in the config; nothing else changes.

### 5.5 `LoadingBoundary` (rules F8, NFR-01 animations)
```tsx
<LoadingBoundary query={q} skeleton={<ListingGridSkeleton/>} empty={<EmptyState …/>}>{data => …}</LoadingBoundary>
```
Handles pending (skeleton with Framer fade), error (`ErrorState` shows `error.message` from API + Retry), empty. Mutations use the shared toast on error with the API's human-readable message (NFR-03).

### 5.6 Theming, language, responsiveness (NFR-01)
* Tokens in `styles/tokens.css` as CSS variables under `:root` and `[data-theme="dark"]`; Tailwind maps colors to variables. `useTheme` applies `data-theme` from `me.settings.theme` (`light|dark|device`; `device` follows `prefers-color-scheme`). Changing it calls `PATCH /me/settings`.
* Language `en|bn` from `me.settings.language`; all user-visible strings through `t()`; `format.ts` renders ৳ amounts, sqft and (for `bn`) Bengali digits. Pre-login language falls back to browser language.
* Mobile-first. Breakpoints `sm 640 / md 768 / lg 1024`. Dashboard: bottom tab bar on `<md`, sidebar on `≥md`. Browse: filter drawer on mobile, side panel on desktop; list/map toggle always visible. Tables become stacked cards on `<md` (`DataTable` handles it).

### 5.7 Realtime chat hook
`useChatSocket(conversationId)`: `POST /ws/ticket` → open `WS /ws/chat?ticket=…` → on message, `queryClient.setQueryData` appends to the messages query; reconnect with exponential backoff (1 s → 30 s), re-fetch missed messages on reconnect. No encryption logic here.

---

## 6. Route table

| Path | Page | Guard / capability |
|---|---|---|
| `/` | Landing | public |
| `/login`, `/signup` | Auth pages | public (redirect if logged in) |
| `/eula` | EULA accept | authenticated |
| `/app` → redirect `/app/dashboard` | | `RequireAuth` |
| `/app/dashboard` | Role dashboard (same layout, config-driven) | any role |
| `/app/profile`, `/app/preferences`, `/app/settings` | ProfileForm / PreferencesForm / Settings (theme, language, 2FA, notifications, blocks) | any |
| `/app/listings`, `/app/listings/new`, `/app/listings/:id/edit` | Host listing management | `listing.create` |
| `/app/browse?view=list\|map&tab=listings\|hosts\|tenants&…filters` | Browse (list or **map** view) | `listing.browse` (tenants tab: `tenant.browse`) |
| `/app/browse/listings/:id` | Listing detail (photos, restrictions, host reputation, rate/report/inquire/book/favorite, match breakdown) | `listing.browse` |
| `/app/browse/hosts/:id`, `/app/browse/tenants/:id` | Person detail (tier-limited fields as returned) | `listing.browse` / `tenant.browse` |
| `/app/compare?kind=…&ids=…` | Comparator | `listing.browse` |
| `/app/favorites`, `/app/saved-searches` | Lists | tenant |
| `/app/inbox`, `/app/inbox/:conversationId` | Inquiries + chat | `inquiry.send` or host |
| `/app/bookings` | Bookings/tenancies | tenant or host |
| `/app/analytics`, `/app/analytics/areas/:id` | Rental analysis | any |
| `/app/notifications` | Notifications | any |
| `/app/admin/*` | Admin console (overview, users, interactions, transactions, reports, verification, audit, ML) | `admin.*` |

Map and Comparator are **views opened from Browse**, as in the module map: the map toggle swaps the list for `MapView` while keeping the same filters; the `CompareTray` (sticky bar showing selected items from any `ListingCard`) opens `/app/compare`.

---

## 7. Key shared components (spec for the builder)

| Component | Props (essentials) | Used by |
|---|---|---|
| `ListingCard` | `listing: ListingCard` (generated type), `variant`, `selectable?`, `onFavorite?` | Browse, Favorites, Recommendations, Host dashboard, Compare tray, Map popup |
| `UserCard` | `user: PublicProfile`, `extras?` (match %, household chips if present in payload) | Hosts tab, Recommended tenants, Inbox header |
| `ScoreBadge` | `value: number` (0–100) | cards, detail ("93% match"), recommended tenants |
| `RatingStars` + `ReputationBadge` | `value, count, verified` | everywhere a person/listing shows reputation |
| `FilterPanel` | `filters, onChange` (from `useUrlFilters`) | Browse, Map, SavedSearchForm |
| `DataTable` | `columns, rows, onSort?` | admin, analytics rankings, bookings |
| `StatCard` | `label, value, delta?` | dashboards |
| `CompareTable` | `{columns, rows}` from API | Compare page |
| `PhotoGallery` | `media[]` (signed URLs from API) | detail, edit wizard |
| `ReportDialog` | `{target}` | listing detail, person detail |
| `PageTransition` | children | all routes (Framer, 150 ms) |

---

## 8. Incremental development lifecycle (no agile ceremonies — NFR-05)

**Model:** *Incremental.* Same increments as the backend. Each goes through five documented phases, is frozen, and tagged `fe-I{n}`.

1. **Requirements** — FR/NFR ids covered, written into `docs/increments/I{n}-*.md` (shared file; add a "Frontend" section).
2. **Design** — list routes, components (reused vs new), API operations consumed; screenshot/wireframe sketch of each page (low-fi is fine) added to the doc.
3. **Implementation** — only the files named below.
4. **Verification** — `tsc`, ESLint, Vitest, a Playwright smoke path, manual check at 360 px and 1280 px in light **and** dark.
5. **Documentation & release** — fill "Results / deviations" in the doc, tag.

**Definition of Done (every increment):** no rule F1–F10 violation · `pnpm gen:api` run and committed · loading, empty and error states exist for every data view · works at 360 px and 1280 px, light and dark, en and bn · a11y basics (labels, focus order, contrast, keyboard) · increment doc updated.

---

### I0 — Foundation
*Covers:* NFR-01 (base), NFR-05.
- [ ] Scaffold Vite + TS strict + Tailwind + shadcn; ESLint/Prettier; Vitest; CI job.
- [ ] `styles/tokens.css` (light/dark variables), `useTheme`, `i18n` (en + bn skeleton), `format.ts`.
- [ ] `shared/ui/*` primitives: Button, Input, Select, Checkbox, Switch, Slider, Card, Modal, Drawer, Tabs, Badge, Skeleton, Toast, EmptyState, ErrorState.
- [ ] `LoadingBoundary`, `PageTransition`, `DataTable`, `Pagination`.
- [ ] `api/client.ts`, `api/hooks.ts`, `gen:api` script, Vite proxy.
- [ ] `PublicLayout`, `DashboardLayout` (empty nav), router with a `/health` demo page calling `/health`.
**Verify:** page renders in light/dark; skeleton shows while `/health` pending; failed call shows `ErrorState` with the API message.

### I1 — Landing, Auth, Privilege (UI)
*Covers:* FR-01, NFR-02, NFR-06 (EULA).
- [ ] `landing` page (hero, how it works, featured stats later; CTA).
- [ ] `auth`: Login, Signup (role selector tenant/host, EULA checkbox with link, version from `/eula/current`), MFA code step, password-reset request, `/eula` re-accept page.
- [ ] `shared/auth`: `AuthProvider`, `RequireAuth`, `Can`, `useCan`, silent refresh on load, 401 retry middleware.
- [ ] `applyServerErrors` helper used by all forms from now on.
**Verify:** signup → lands on dashboard; wrong password shows API message; MFA path; blocked/EULA error codes route correctly; tenant cannot see host-only nav items (and direct URL gets the backend 403 page).

### I2 — Dashboards, Profile, Preferences, Settings
*Covers:* FR-01, FR-03, NFR-01 (theme/language persisted).
- [ ] `nav.config.ts` per role; `dashboard` page rendering sections from `GET /me/dashboard` (each section = `StatCard`/list, hidden when empty).
- [ ] `ProfileForm` + `PreferencesForm` (field configs: tenant prefs incl. areas/types/amenities pickers, host tenant-criteria toggles).
- [ ] Settings: theme (light/dark/device), language, notification switches, 2FA enrol (QR from API) / disable, blocks list.
- [ ] Public profile page `/app/browse/hosts/:id` shell (tiered fields as returned).
**Verify:** change theme/language → persists after reload; phone validation error shows human message under the field; preferences round-trip.

### I3 — Host Listing Management
*Covers:* FR-02, FR-03, FR-10 (provenance display).
- [ ] `listings-manage`: list of own listings (status chips: draft/available/upcoming/occupied, freshness, verification), create/edit **wizard** (Basics → Pricing → Location → Details & amenities → Restrictions → Photos → Review). One form component reused for create and edit.
- [ ] Location step: Google Map with draggable pin → `lat,lng` (map only emits coordinates; backend assigns area).
- [ ] Photo upload (multi-file, progress, reorder, set cover), state controls (publish / mark upcoming / mark occupied) through `ConfirmDialog`.
- [ ] "Interested tenants" panel (from `/listings/{id}/interested`).
- [ ] Rent-estimate helper button (stubbed until I9, hidden if capability/endpoint absent).
**Verify:** invalid input shows backend field errors; edit another host's listing URL → error page; drafts never appear in browse.

### I4 — Browse, Search, Favorites, Saved Searches
*Covers:* FR-04, MVP.
- [ ] `useUrlFilters`, `filterConfig`, `FilterPanel` (primary + "More filters", mobile drawer).
- [ ] Browse page: tabs (Listings, Hosts, Recommended tenants for hosts), result count + sort select, paginated grid/row toggle, `ListingCard` (favorite heart, compare checkbox), `CompareTray` (state only; opens in I10).
- [ ] Listing detail page: gallery, key facts, restriction chips, amenities, provenance block (source, collected date, last verified, verification & freshness badges), host `UserCard`, report button. Sends `view` event on mount and `dwell_seconds` on unload/route change (`navigator.sendBeacon`).
- [ ] Favorites page, Saved searches (create from current filters, list, toggle notify, run = navigate to Browse with stored filters), Notifications bell + page.
- [ ] "Scale of availability" strip: area chips with counts (from `/analytics/areas`) so users see where listings are without being overwhelmed.
**Verify:** reload keeps filters; copy-paste URL reproduces results; saved search opens the same result set; empty result shows suggestion to relax filters.

### I5 — Map View (inside Browse)
*Covers:* FR-05.
- [ ] `map/MapView`: Google Map, markers from `/map/markers` with the current URL filters + `bbox` on `idle` (debounced), clustering via `markerclusterer`, price-label markers.
- [ ] Marker click → `map-popup` `ListingCard` using `GET /browse/listings?ids=…` (price, rating, photo, link).
- [ ] Area select: draw/click an area from `/map/areas` GeoJSON → sets `area_ids` filter. "Search this area" button. Radius search: click a point + radius slider → `near_lat/near_lng/radius_m`.
- [ ] Toggle in Browse header (`?view=map`) — list and map share `FilterPanel`.
- [ ] Heatmap/choropleth toggle (density, rent) via deck.gl overlay or polygon fill from `/map/heatmap` / `/map/areas`.
**Verify:** panning refreshes markers; truncated notice when API says `truncated`; same filters give the same listings as list view; works with touch on 360 px.

### I6 — Inquiries, Chat, Notifications
*Covers:* FR-06.
- [ ] `chat`: `InquiryDialog` (from listing detail), Inbox (conversation list with last message, unread dots, inquiry status chip), Thread (messages, composer, read state), `useChatSocket`.
- [ ] Host: respond/decline controls on inquiries; "message tenant" from Host Dashboard.
- [ ] Notification toasts for `new_message` while on other pages (poll `/me/notifications` every 30 s; no extra socket).
- [ ] Message-history-purged banner when API returns `purged_before`.
**Verify:** two browsers exchange messages live; reconnect after network drop; blocked user sees API error toast; mobile thread layout (composer above keyboard).

### I7 — Bookings, Ratings, Reputation, Reports
*Covers:* FR-06 (booking), FR-07.
- [ ] `bookings`: "Hold this property" on detail (shows hold expiry countdown from API timestamp), tenant/host booking pages, host "Confirm handover" action, tenancy list.
- [ ] `ratings`: `RateDialog` (overall + dimension sliders from `/meta/reference`; shown only if `GET /ratings/eligibility` says eligible; explains weight in plain words using the `level` returned), ratings list on person page, `ReputationBadge` everywhere.
- [ ] `ReportDialog` wired on listing and person pages.
**Verify:** rate button hidden/disabled with explanation when not eligible; duplicate rating shows API message; hold countdown reaches zero → refetch.

### I8 — Rental Analysis (Analytics)
*Covers:* FR-09.
- [ ] `analytics` page: city summary `StatCard`s (average/median rent, active listings), ranking tables (most expensive/affordable areas, rent per sqft), bar/line charts (Recharts) for rent ranges and property-type distribution, area detail page (history, price bands).
- [ ] Heatmap panel reuses I5 map component with `metric` switch.
- [ ] Listing detail: **price assessment chip** ("Fair price", "12 % above expected") from `/analytics/assessment/{id}` with tooltip text from the API (tree explanation).
- [ ] Experimental bounce rating: render only if the API includes `experimental_score`; label it "Experimental".
**Verify:** all numbers are straight from API responses; charts readable in dark mode and at 360 px.

### I9 — Recommendations
*Covers:* FR-11, MVP.
- [ ] `ScoreBadge` on cards and detail; "Recommended for you" sort (`sort=match`) default for tenants who have preferences; match breakdown popover (from `breakdown`).
- [ ] Tenant dashboard widget (top recommendations); Host: "Recommended tenants" tab using `UserCard` + `ScoreBadge` (fields exactly as returned; do not try to show missing ones).
- [ ] Host create-listing: "Expected rent" helper calls `POST /listings/rent-estimate` and shows estimate with range.
- [ ] Empty state when no preferences: CTA to `/app/preferences`.
**Verify:** badge absent when API omits `match_pct`; recommended tenants list never shows phone before a connection.
**→ Tag `v0.1-mvp` together with backend.**

### I10 — Comparator
*Covers:* FR-08.
- [ ] `compareStore` (kind + ids, max 4, persists in `sessionStorage` via zustand middleware), `CompareTray` fully wired, `/app/compare` page rendering `CompareTable` from `POST /compare`; highlights `best_index` cells; remove-column button; mobile = horizontal scroll with sticky label column.
- [ ] Works for listings (cards), hosts (`UserCard`), tenants (host only).
**Verify:** cannot mix kinds; 2–4 limit message; table identical on desktop/mobile data.

### I11 — Admin Console
*Covers:* FR-07, FR-10, NFR-04, NFR-06.
- [ ] `admin` layout reusing `DashboardLayout` with admin nav; Overview (`StatCard`s), Users / Interactions / Transactions tables (`DataTable` with server-side paging and filters), Reports queue + detail (action form → moderation action), Audit log, Listing verification action, CSV import, ML model list + "Train now".
- [ ] Host verification: `/app/verification` page — NID upload with an explicit notice that the image is deleted after review; status tracker.
**Verify:** non-admin cannot reach `/app/admin/*`; every action shows a confirmation and the API result.

### I12 — Hardening and Release
- [ ] Lighthouse pass (performance ≥ 80 mobile): route-level code splitting (map, charts, admin lazy), image `loading="lazy"` + sized, preconnect for fonts/Maps.
- [ ] Accessibility sweep (axe), keyboard-only run through signup → search → inquiry → rate.
- [ ] Bengali translation completeness check (`i18n` key diff script), RTL not needed.
- [ ] Playwright end-to-end smoke: signup → create listing (host) → search (tenant) → favorite → inquiry → chat → rate.
- [ ] Production build, env docs, deployment notes; final docs; tag `v1.0`.

---

## 9. Testing strategy

* **Unit/component (Vitest + RTL):** `useUrlFilters` (parse/serialise round-trip), `applyServerErrors`, `format.ts`, `<Can>`, `LoadingBoundary` states, `FilterPanel` renders `primary` vs "More filters" from config.
* **API-aware tests:** MSW handlers typed from `schema.d.ts` so contract drift fails compilation.
* **E2E (Playwright):** one smoke path per release increment; run against the real backend + test Supabase in CI nightly.
* **Visual checks (manual, recorded in the increment doc):** 360 px and 1280 px × light/dark × en/bn.

## 10. Assumptions to confirm

1. Browsing requires login (module map starts at Login). If anonymous browsing is wanted, only `RequireAuth` placement and backend `ROLE_CAPS` change.
2. The "Recommended tenants" tab is host-only; the Tenant Dashboard's "find tenants" is hidden unless the backend grants `tenant.browse` (default off).
3. Google Maps requires an API key with billing enabled; if that is a blocker, keep all map code behind `map/MapView.tsx` so MapLibre/OSM can replace it without touching other features.
4. Chat is presented as "private", not "end-to-end encrypted" (server-side encryption at rest).
