"""SQL for browse: detail, hosts, events, favorites, saved searches, notifications."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.core.sqlbuilder import Sql
from app.supabase_handler.handler import SupabaseHandler
from app.supabase_handler.repo import Repo


class SavedSearchesRepo(Repo):
    table = "saved_searches"
    pk = "search_id"
    columns = frozenset({"tenant_id", "name", "filters", "notify_on_match", "last_notified_at"})
    select_cols = (
        "search_id, tenant_id, name, filters, notify_on_match, last_notified_at, created_at"
    )


_BLOCK = (
    "not exists (select 1 from user_blocks b where "
    "(b.blocker_id = {me} and b.blocked_id = {other}) or "
    "(b.blocker_id = {other} and b.blocked_id = {me}))"
)


async def detail_row(
    db: SupabaseHandler, listing_id: UUID, viewer_id: UUID
) -> dict[str, Any] | None:
    return await db.fetchrow(
        """
        select l.listing_id, l.title, l.description, l.monthly_rent::float as monthly_rent,
               l.security_deposit::float as security_deposit,
               l.service_charge::float as service_charge, l.utilities_included, l.rent_negotiable,
               l.contact_name, l.source_type::text as source_type, l.source_reference, l.source_url,
               l.collected_at, l.last_verified_at,
               l.verification_status::text as verification_status,
               l.freshness_status::text as freshness_status,
               case when p.host_id is null then l.contact_phone end as contact_phone,
               p.property_id, p.host_id, p.area_id, p.address_line, p.size_sqft, p.bedrooms,
               p.bathrooms, p.balconies, p.floor_number, p.total_floors,
               p.furnishing::text as furnishing, p.facing::text as facing,
               p.gas_supply::text as gas_supply,
               ST_Y(p.location::geometry) as latitude, ST_X(p.location::geometry) as longitude,
               a.name as area_name, pt.code as property_type,
               case when al.listing_id is not null then 'available'
                    when ul.listing_id is not null then 'upcoming' else 'occupied' end as state,
               ul.expected_available_date,
               exists(select 1 from favorite_listings f
                      where f.listing_id = l.listing_id and f.tenant_id = $2) as is_favorite
        from listings l
        join properties p on p.property_id = l.property_id
        join property_types pt on pt.type_id = p.type_id
        left join areas a on a.area_id = p.area_id
        left join available_listings al on al.listing_id = l.listing_id
        left join upcoming_listings ul on ul.listing_id = l.listing_id
        left join occupied_listings ol on ol.listing_id = l.listing_id
        where l.listing_id = $1 and l.deleted_at is null
          and (al.listing_id is not null or ul.listing_id is not null or ol.listing_id is not null)
          and (p.host_id is null or """
        + _BLOCK.format(me="$2", other="p.host_id")
        + ")",
        listing_id,
        viewer_id,
    )


async def amenity_codes(db: SupabaseHandler, property_id: UUID) -> list[str]:
    rows = await db.fetch(
        "select a.code from property_amenities pa join amenities a using (amenity_id) "
        "where pa.property_id = $1 order by a.name",
        property_id,
    )
    return [r["code"] for r in rows]


async def nearby_landmarks(db: SupabaseHandler, property_id: UUID) -> list[dict[str, Any]]:
    return await db.fetch(
        "select lm.name, lm.landmark_type::text as landmark_type, pl.distance_m "
        "from property_landmarks pl join landmarks lm using (landmark_id) "
        "where pl.property_id = $1 order by pl.distance_m limit 10",
        property_id,
    )


async def restrictions_row(db: SupabaseHandler, listing_id: UUID) -> dict[str, Any] | None:
    from app.modules.listings.repo import get_restrictions

    return await get_restrictions(db, listing_id)


async def host_brief(db: SupabaseHandler, host_id: UUID) -> dict[str, Any] | None:
    return await db.fetchrow(
        "select id, name, avatar_url, rating::float as rating, rating_count, is_verified "
        "from v_public_profiles where id = $1",
        host_id,
    )


async def match_breakdown(db: SupabaseHandler, tenant_id: UUID, listing_id: UUID) -> dict | None:
    row = await db.fetchrow(
        "select breakdown from recommendations "
        "where tenant_id = $1 and listing_id = $2 and model_id is null",
        tenant_id,
        listing_id,
    )
    return row["breakdown"] if row else None


async def record_event(
    db: SupabaseHandler,
    listing_id: UUID,
    user_id: UUID | None,
    event_type: str,
    dwell: int | None = None,
    session_id: str | None = None,
) -> None:
    await db.execute(
        "insert into listing_events (listing_id, user_id, event_type, dwell_seconds, session_id) "
        "values ($1, $2, $3::listing_event_type, $4, $5)",
        listing_id,
        user_id,
        event_type,
        dwell,
        session_id,
    )


async def set_last_view_dwell(
    db: SupabaseHandler, listing_id: UUID, user_id: UUID, dwell: int
) -> None:
    await db.execute(
        """
        update listing_events set dwell_seconds = $3
        where event_id = (select event_id from listing_events
                          where listing_id = $1 and user_id = $2 and event_type = 'view'
                          order by occurred_at desc limit 1)
        """,
        listing_id,
        user_id,
        dwell,
    )


async def list_hosts(
    db: SupabaseHandler,
    viewer_id: UUID,
    q: str | None,
    min_rating: float | None,
    verified_only: bool,
    limit: int,
    offset: int,
) -> tuple[list[dict[str, Any]], int]:
    sql = Sql()
    sql.raw("pp.role = 'host'")
    sql.raw(_BLOCK.format(me=sql.ph(viewer_id), other="pp.id"))
    if q:
        sql.add("pp.name ILIKE {}", f"%{q}%")
    if min_rating is not None:
        sql.add("pp.rating >= {}", min_rating)
    if verified_only:
        sql.raw("pp.is_verified IS TRUE")
    where = sql.where()
    total = await db.fetchval(
        f"select count(*)::int from v_public_profiles pp {where}", *sql.params
    )
    lim, off = sql.ph(limit), sql.ph(offset)
    rows = await db.fetch(
        f"""
        select pp.id, pp.name, pp.avatar_url, pp.is_verified, pp.rating::float as rating,
               pp.rating_count,
               (select count(*)::int from v_available_listings v where v.host_id = pp.id)
                 as active_listings
        from v_public_profiles pp {where}
        order by pp.rating desc nulls last, pp.name limit {lim} offset {off}
        """,
        *sql.params,
    )
    return rows, total


async def favorite_ids(
    db: SupabaseHandler, tenant_id: UUID, limit: int, offset: int
) -> tuple[list[UUID], int]:
    total = await db.fetchval(
        "select count(*)::int from favorite_listings where tenant_id = $1", tenant_id
    )
    rows = await db.fetch(
        "select listing_id from favorite_listings where tenant_id = $1 "
        "order by created_at desc limit $2 offset $3",
        tenant_id,
        limit,
        offset,
    )
    return [r["listing_id"] for r in rows], total


async def add_favorite(db: SupabaseHandler, tenant_id: UUID, listing_id: UUID) -> bool:
    result = await db.execute(
        "insert into favorite_listings (tenant_id, listing_id) values ($1, $2) "
        "on conflict do nothing",
        tenant_id,
        listing_id,
    )
    return result.endswith(" 1")


async def remove_favorite(db: SupabaseHandler, tenant_id: UUID, listing_id: UUID) -> bool:
    result = await db.execute(
        "delete from favorite_listings where tenant_id = $1 and listing_id = $2",
        tenant_id,
        listing_id,
    )
    return result.endswith(" 1")


async def notifications_page(
    db: SupabaseHandler, user_id: UUID, unread_only: bool, limit: int, offset: int
) -> tuple[list[dict[str, Any]], int, int]:
    extra = " and not is_read" if unread_only else ""
    total = await db.fetchval(
        f"select count(*)::int from notifications where user_id = $1{extra}", user_id
    )
    unread = await db.fetchval(
        "select count(*)::int from notifications where user_id = $1 and not is_read", user_id
    )
    rows = await db.fetch(
        f"select notification_id, type::text as type, title, body, payload, is_read, created_at "
        f"from notifications where user_id = $1{extra} order by created_at desc "
        f"limit $2 offset $3",
        user_id,
        limit,
        offset,
    )
    return rows, total, unread


async def mark_read(db: SupabaseHandler, user_id: UUID, ids: list[UUID] | None) -> None:
    if ids is None:
        await db.execute(
            "update notifications set is_read = true where user_id = $1 and not is_read", user_id
        )
    else:
        await db.execute(
            "update notifications set is_read = true "
            "where user_id = $1 and notification_id = any($2::uuid[])",
            user_id,
            ids,
        )


async def notify_targets(db: SupabaseHandler) -> list[dict[str, Any]]:
    return await db.fetch(
        "select search_id, tenant_id, name, filters from saved_searches where notify_on_match"
    )


async def already_notified(
    db: SupabaseHandler, user_id: UUID, search_id: UUID, listing_id: UUID
) -> bool:
    return bool(
        await db.fetchval(
            "select exists(select 1 from notifications where user_id = $1 "
            "and type = 'saved_search_match' and payload->>'search_id' = $2 "
            "and payload->>'listing_id' = $3)",
            user_id,
            str(search_id),
            str(listing_id),
        )
    )


async def recently_published(db: SupabaseHandler, hours: int = 2) -> list[UUID]:
    rows = await db.fetch(
        "select distinct listing_id from listing_state_history "
        "where to_state = 'available' and changed_at > now() - make_interval(hours => $1)",
        hours,
    )
    return [r["listing_id"] for r in rows]
