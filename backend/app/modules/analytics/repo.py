"""SQL for rental analytics (live aggregates plus the daily area snapshots)."""

from __future__ import annotations

from typing import Any

from app.supabase_handler.handler import SupabaseHandler

_STAT_COLS = """
a.area_id, a.name, a.name_bn, s.snapshot_date, s.listing_count,
s.avg_rent::float as avg_rent, s.median_rent::float as median_rent,
s.p25_rent::float as p25_rent, s.p75_rent::float as p75_rent,
s.min_rent::float as min_rent, s.max_rent::float as max_rent,
s.avg_size_sqft::float as avg_size_sqft, s.avg_rent_per_sqft::float as avg_rent_per_sqft,
coalesce(s.property_type_distribution, '{}'::jsonb) as property_type_distribution
"""

# Whitelisted so the metric name can be interpolated into ORDER BY safely.
METRIC_COLUMN = {
    "avg_rent": "s.avg_rent",
    "median_rent": "s.median_rent",
    "listing_count": "s.listing_count",
    "avg_rent_per_sqft": "s.avg_rent_per_sqft",
}

BANDS = [(0, 10000), (10000, 20000), (20000, 30000), (30000, 45000), (45000, 60000), (60000, None)]


async def city_summary(db: SupabaseHandler) -> dict[str, Any]:
    row = await db.fetchrow(
        """
        select count(*)::int as active_listings,
               count(distinct area_id)::int as areas_with_listings,
               round(avg(monthly_rent), 2)::float as avg_rent,
               round((percentile_cont(0.5) within group (order by monthly_rent))::numeric, 2)::float
                 as median_rent,
               min(monthly_rent)::float as min_rent, max(monthly_rent)::float as max_rent,
               round(avg(rent_per_sqft), 2)::float as avg_rent_per_sqft
        from v_available_listings
        """
    )
    types = await db.fetch(
        "select property_type, count(*)::int as n from v_available_listings "
        "group by 1 order by 2 desc"
    )
    return {**(row or {}), "type_distribution": {t["property_type"]: t["n"] for t in types}}


async def latest_area_stats(
    db: SupabaseHandler, metric: str, descending: bool
) -> list[dict[str, Any]]:
    column = METRIC_COLUMN[metric]
    direction = "desc" if descending else "asc"
    return await db.fetch(
        f"""
        select {_STAT_COLS}, rank() over (order by {column} {direction} nulls last)::int as rank
        from areas a
        join lateral (select * from area_rental_stats r where r.area_id = a.area_id
                      order by r.snapshot_date desc limit 1) s on true
        order by rank, a.name
        """
    )


async def area_stat(db: SupabaseHandler, area_id: int) -> dict[str, Any] | None:
    return await db.fetchrow(
        f"""
        select {_STAT_COLS}
        from areas a
        join lateral (select * from area_rental_stats r where r.area_id = a.area_id
                      order by r.snapshot_date desc limit 1) s on true
        where a.area_id = $1
        """,
        area_id,
    )


async def area_history(db: SupabaseHandler, area_id: int, days: int) -> list[dict[str, Any]]:
    return await db.fetch(
        """
        select snapshot_date, listing_count, avg_rent::float as avg_rent,
               median_rent::float as median_rent
        from area_rental_stats
        where area_id = $1 and snapshot_date >= current_date - $2::int
        order by snapshot_date
        """,
        area_id,
        days,
    )


async def area_exists(db: SupabaseHandler, area_id: int) -> bool:
    return bool(await db.fetchval("select exists(select 1 from areas where area_id = $1)", area_id))


async def band_counts(db: SupabaseHandler, area_id: int) -> list[int]:
    cases = ", ".join(
        f"count(*) filter (where monthly_rent >= {lo}"
        + (f" and monthly_rent < {hi}" if hi else "")
        + ")::int"
        for lo, hi in BANDS
    )
    row = await db.fetchrow(f"select {cases} from v_available_listings where area_id = $1", area_id)
    return list((row or {}).values()) or [0] * len(BANDS)


async def snapshot_count(db: SupabaseHandler) -> int:
    return await db.fetchval("select count(*)::int from area_rental_stats")


async def refresh_area_stats(db: SupabaseHandler) -> None:
    await db.execute("select fn_refresh_area_rental_stats()")


async def refresh_listing_metrics(db: SupabaseHandler) -> None:
    await db.execute("select fn_refresh_listing_metrics()")


async def compute_bounce_scores(db: SupabaseHandler) -> int:
    """experimental_score = 1 + 4 * (1 - (bounces + 2) / (views + 4)), only with >= 20 views."""
    result = await db.execute(
        "update listing_metrics set experimental_score = "
        "greatest(1, least(5, round("
        "1 + 4 * (1 - (bounce_count + 2)::numeric / (view_count + 4)), 2)))"
        " where view_count >= 20"
    )
    return int(result.rsplit(" ", 1)[-1])
