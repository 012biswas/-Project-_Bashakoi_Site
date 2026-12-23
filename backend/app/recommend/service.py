"""Recommendation refresh: best-fit listings for tenants and best-fit tenants for listings."""

from __future__ import annotations

import asyncio
import logging
from typing import Any
from uuid import UUID

from app.core.errors import Forbidden, NotFound
from app.core.events import LISTING_PUBLISHED, PREFERENCES_CHANGED, bus
from app.modules.browse.filters import ListingFilter, listing_query
from app.recommend.scoring import score
from app.supabase_handler.handler import SupabaseHandler

log = logging.getLogger("bashakoi.recommend")
TOP_N = 50
MAX_TENANTS_PER_LISTING = 500
STALE_HOURS = 6

CANDIDATE_SELECT = (
    "v.listing_id, v.monthly_rent::float as monthly_rent, v.area_id, v.latitude, v.longitude, "
    "v.bedrooms, v.size_sqft, v.property_type, v.furnishing::text as furnishing, "
    "v.host_rating::float as host_rating, "
    "(select coalesce(array_agg(a.code), '{}') from property_amenities pa "
    "join amenities a on a.amenity_id = pa.amenity_id where pa.property_id = v.property_id) "
    "as amenity_codes"
)


async def tenant_context(db: SupabaseHandler, tenant_id: UUID) -> dict[str, Any] | None:
    """Preferences plus resolved area centroids / codes. None when the tenant has no preferences."""
    prefs = await db.fetchrow(
        "select budget_min::float as budget_min, budget_max::float as budget_max, min_bedrooms, "
        "min_size_sqft, max_size_sqft, furnishing::text as furnishing "
        "from tenant_preferences where tenant_id = $1",
        tenant_id,
    )
    if prefs is None:
        return None
    links = await db.fetchrow(
        """
        select
          coalesce((select array_agg(area_id) from tenant_preferred_areas
                    where tenant_id = $1), '{}') as preferred_area_ids,
          coalesce((select array_agg(pt.code) from tenant_preferred_property_types tp
                    join property_types pt using (type_id) where tp.tenant_id = $1),
                   '{}') as preferred_type_codes,
          coalesce((select array_agg(a.code) from tenant_preferred_amenities ta
                    join amenities a using (amenity_id) where ta.tenant_id = $1),
                   '{}') as preferred_amenity_codes
        """,
        tenant_id,
    )
    centroids = await db.fetch(
        "select ST_Y(a.centroid::geometry) as lat, ST_X(a.centroid::geometry) as lng "
        "from tenant_preferred_areas tpa join areas a using (area_id) "
        "where tpa.tenant_id = $1 and a.centroid is not null",
        tenant_id,
    )
    return {
        **prefs,
        **(links or {}),
        "preferred_centroids": [(c["lat"], c["lng"]) for c in centroids],
    }


async def refresh_for_tenant(db: SupabaseHandler, tenant_id: UUID) -> int:
    """Rebuild this tenant's top-N. Hard filter (compatibility) comes from the shared builder."""
    ctx = await tenant_context(db, tenant_id)
    if ctx is None:
        return 0
    f = ListingFilter(compatible_only=True)
    sql, params = listing_query(
        f, {"id": tenant_id, "role": "tenant"}, CANDIDATE_SELECT, order=False, limit=2000
    )
    scored = []
    for row in await db.fetch(sql, *params):
        value, breakdown = score(ctx, row)
        scored.append((row["listing_id"], value, breakdown))
    scored.sort(key=lambda s: s[1], reverse=True)
    top = scored[:TOP_N]
    async with db.tx() as conn:
        await conn.execute(
            "delete from recommendations where tenant_id = $1 and model_id is null", tenant_id
        )
        await conn.executemany(
            "insert into recommendations (tenant_id, listing_id, score, breakdown) "
            "values ($1, $2, $3, $4)",
            [(tenant_id, lid, val, bd) for lid, val, bd in top],
        )
    return len(top)


async def refresh_for_listing(db: SupabaseHandler, listing_id: UUID) -> int:
    """Score one listing against every tenant that has preferences (same ``score()``)."""
    cand_sql, cand_params = listing_query(
        ListingFilter(ids=[listing_id], compatible_only=False),
        None,
        CANDIDATE_SELECT,
        order=False,
        paginate=False,
    )
    row = await db.fetchrow(cand_sql, *cand_params)
    if row is None:
        return 0
    tenants = await db.fetch(
        "select tenant_id from tenant_preferences limit $1", MAX_TENANTS_PER_LISTING
    )
    written = 0
    for t in tenants:
        tid = t["tenant_id"]
        ok = await db.fetchval("select fn_is_compatible($1, $2)", tid, listing_id)
        ctx = await tenant_context(db, tid) if ok else None
        if ctx is None:
            await db.execute(
                "delete from recommendations where tenant_id = $1 and listing_id = $2 "
                "and model_id is null",
                tid,
                listing_id,
            )
            continue
        value, breakdown = score(ctx, row)
        async with db.tx() as conn:
            await conn.execute(
                "delete from recommendations where tenant_id = $1 and listing_id = $2 "
                "and model_id is null",
                tid,
                listing_id,
            )
            await conn.execute(
                "insert into recommendations (tenant_id, listing_id, score, breakdown) "
                "values ($1, $2, $3, $4)",
                tid,
                listing_id,
                value,
                breakdown,
            )
        written += 1
    return written


async def refresh_all_tenants(db: SupabaseHandler) -> int:
    rows = await db.fetch("select tenant_id from tenant_preferences")
    for r in rows:
        await refresh_for_tenant(db, r["tenant_id"])
    return len(rows)


async def ensure_fresh(db: SupabaseHandler, tenant_id: UUID) -> None:
    """Lazy refresh: rebuild when there are no rows or the newest row is older than 6 hours."""
    fresh = await db.fetchval(
        "select exists(select 1 from recommendations where tenant_id = $1 and model_id is null "
        "and generated_at > now() - make_interval(hours => $2))",
        tenant_id,
        STALE_HOURS,
    )
    if not fresh:
        await refresh_for_tenant(db, tenant_id)


async def best_tenants(
    db: SupabaseHandler, viewer: dict[str, Any], listing_id: UUID, limit: int
) -> list[dict[str, Any]]:
    """Rows for the recommended-tenants list (the router redacts them by tier)."""
    owner = await db.fetchval(
        "select p.host_id from listings l join properties p using (property_id) "
        "where l.listing_id = $1 and l.deleted_at is null",
        listing_id,
    )
    if owner is None and not await db.fetchval(
        "select exists(select 1 from listings where listing_id = $1 and deleted_at is null)",
        listing_id,
    ):
        raise NotFound("listing.not_found", "Listing not found")
    is_admin = "admin.*" in viewer["capabilities"]
    can_browse_tenants = "tenant.browse" in viewer["capabilities"]
    if owner != viewer["id"] and not (is_admin or can_browse_tenants):
        raise Forbidden("auth.forbidden", "Only the listing's host can see recommended tenants")
    if not await db.fetchval(
        "select exists(select 1 from recommendations where listing_id = $1 and model_id is null)",
        listing_id,
    ):
        await refresh_for_listing(db, listing_id)
    return await db.fetch(
        """
        select pp.id, pp.role, pp.name, pp.avatar_url, pp.bio, pp.is_verified,
               pp.rating, pp.rating_count,
               t.occupation, t.household_type, t.has_pets, t.has_children, t.smokes,
               t.gender, t.household_size, u.phone,
               r.score::float as match_pct, r.breakdown
        from recommendations r
        join v_public_profiles pp on pp.id = r.tenant_id
        join users u on u.id = r.tenant_id
        join tenants t on t.user_id = r.tenant_id
        where r.listing_id = $1 and r.model_id is null
          and not exists (select 1 from user_blocks b
                          where (b.blocker_id = $2 and b.blocked_id = r.tenant_id)
                             or (b.blocker_id = r.tenant_id and b.blocked_id = $2))
        order by r.score desc limit $3
        """,
        listing_id,
        viewer["id"],
        limit,
    )


def _spawn(coro: Any) -> None:
    task = asyncio.create_task(coro)
    task.add_done_callback(
        lambda t: t.exception() and log.error("refresh failed: %s", t.exception())
    )


def register_observers(db: SupabaseHandler) -> None:
    async def on_preferences(payload: dict[str, Any]) -> None:
        _spawn(refresh_for_tenant(db, payload["tenant_id"]))

    async def on_published(payload: dict[str, Any]) -> None:
        _spawn(refresh_for_listing(db, payload["listing_id"]))

    bus.subscribe(PREFERENCES_CHANGED, on_preferences)
    bus.subscribe(LISTING_PUBLISHED, on_published)
