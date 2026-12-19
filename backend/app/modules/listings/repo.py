"""SQL for host listing management. Multi-table writes receive a transaction connection."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.core.sqlbuilder import point
from app.supabase_handler.handler import SupabaseHandler
from app.supabase_handler.repo import Repo

PROPERTY_COLS = (
    "type_id area_id address_line size_sqft bedrooms bathrooms balconies floor_number "
    "total_floors unit_label furnishing facing gas_supply year_built"
).split()
LISTING_COLS = (
    "title description monthly_rent security_deposit service_charge utilities_included "
    "rent_negotiable contact_name contact_phone contact_email"
).split()
RESTRICTION_COLS = (
    "gender_policy family_allowed bachelor_allowed couples_allowed students_allowed "
    "professionals_allowed pets_allowed children_allowed smoking_allowed rent_freeze_allowed "
    "min_tenant_reputation"
).split()

_STATE_SQL = """
case when al.listing_id is not null then 'available'
     when ul.listing_id is not null then 'upcoming'
     when ol.listing_id is not null then 'occupied'
     else 'draft' end
"""
_STATE_JOINS = """
left join available_listings al on al.listing_id = l.listing_id
left join upcoming_listings ul on ul.listing_id = l.listing_id
left join occupied_listings ol on ol.listing_id = l.listing_id
"""


class PropertiesRepo(Repo):
    table = "properties"
    pk = "property_id"
    columns = frozenset({*PROPERTY_COLS, "host_id"})
    select_cols = "property_id, host_id, " + ", ".join(PROPERTY_COLS)


class ListingsRepo(Repo):
    table = "listings"
    pk = "listing_id"
    columns = frozenset({*LISTING_COLS, "property_id"})


class RestrictionsRepo(Repo):
    table = "listing_restrictions"
    pk = "listing_id"
    columns = frozenset({*RESTRICTION_COLS, "listing_id"})


async def reference_rows(db: SupabaseHandler) -> dict[str, list[dict[str, Any]]]:
    return {
        "areas": await db.fetch("select area_id, name, name_bn from areas order by name"),
        "property_types": await db.fetch(
            "select type_id::int as type_id, code, name, name_bn "
            "from property_types order by type_id"
        ),
        "amenities": await db.fetch(
            "select amenity_id::int as amenity_id, code, name, category "
            "from amenities order by name"
        ),
        "landmarks": await db.fetch(
            "select landmark_id, name, landmark_type::text as landmark_type, area_id "
            "from landmarks order by name"
        ),
        "rating_dimensions": await db.fetch(
            "select dimension_id::int as dimension_id, code, name, applies_to::text as applies_to "
            "from rating_dimensions order by dimension_id"
        ),
    }


async def list_for_host(db: SupabaseHandler, host_id: UUID) -> list[dict[str, Any]]:
    return await db.fetch(
        f"""
        select l.listing_id, l.property_id, l.title, l.monthly_rent::float as monthly_rent,
               l.freshness_status, l.verification_status,
               a.name as area_name, pt.code as property_type, p.bedrooms, p.bathrooms,
               {_STATE_SQL} as state,
               (select pm.storage_path from property_media pm where pm.property_id = p.property_id
                order by pm.is_cover desc, pm.sort_order, pm.uploaded_at limit 1) as cover_path
        from listings l
        join properties p on p.property_id = l.property_id
        join property_types pt on pt.type_id = p.type_id
        left join areas a on a.area_id = p.area_id
        {_STATE_JOINS}
        where p.host_id = $1 and l.deleted_at is null
        order by l.created_at desc
        """,
        host_id,
    )


async def get_detail_row(db: SupabaseHandler, listing_id: UUID) -> dict[str, Any] | None:
    return await db.fetchrow(
        f"""
        select l.listing_id, l.property_id, l.title, l.description,
               l.monthly_rent::float as monthly_rent, l.security_deposit::float as security_deposit,
               l.service_charge::float as service_charge, l.utilities_included, l.rent_negotiable,
               l.contact_name, l.contact_phone, l.contact_email,
               l.freshness_status, l.verification_status,
               p.type_id::int as type_id, p.area_id, p.address_line, p.size_sqft, p.bedrooms,
               p.bathrooms, p.balconies, p.floor_number, p.total_floors, p.unit_label,
               p.furnishing::text as furnishing, p.facing::text as facing,
               p.gas_supply::text as gas_supply, p.year_built,
               ST_Y(p.location::geometry) as latitude, ST_X(p.location::geometry) as longitude,
               a.name as area_name, pt.code as property_type,
               coalesce((select array_agg(pa.amenity_id::int order by pa.amenity_id)
                         from property_amenities pa where pa.property_id = p.property_id),
                        '{{}}') as amenity_ids,
               {_STATE_SQL} as state
        from listings l
        join properties p on p.property_id = l.property_id
        join property_types pt on pt.type_id = p.type_id
        left join areas a on a.area_id = p.area_id
        {_STATE_JOINS}
        where l.listing_id = $1 and l.deleted_at is null
        """,
        listing_id,
    )


async def get_restrictions(db: SupabaseHandler, listing_id: UUID) -> dict[str, Any] | None:
    return await db.fetchrow(
        f"select {', '.join(RESTRICTION_COLS)} from listing_restrictions where listing_id = $1",
        listing_id,
    )


async def ownership(db: SupabaseHandler, listing_id: UUID) -> dict[str, Any] | None:
    return await db.fetchrow(
        """
        select p.property_id, p.host_id, l.deleted_at
        from listings l join properties p on p.property_id = l.property_id
        where l.listing_id = $1
        """,
        listing_id,
    )


async def current_state(db: SupabaseHandler, listing_id: UUID) -> str:
    return await db.fetchval(
        f"""
        select {_STATE_SQL} from listings l {_STATE_JOINS} where l.listing_id = $1
        """,
        listing_id,
    )


async def assign_area(conn: Any, lat: float, lng: float) -> int | None:
    """Boundary containment first, nearest centroid as fallback."""
    pt = point("$1", "$2")
    area = await conn.fetchval(
        f"select area_id from areas where boundary is not null "
        f"and ST_Contains(boundary, {pt}::geometry) limit 1",
        lng,
        lat,
    )
    if area is not None:
        return area
    return await conn.fetchval(
        f"select area_id from areas where centroid is not null order by centroid <-> {pt} limit 1",
        lng,
        lat,
    )


async def insert_location(conn: Any, property_id: UUID, lat: float, lng: float) -> None:
    await conn.execute(
        f"update properties set location = {point('$2', '$3')} where property_id = $1",
        property_id,
        lng,
        lat,
    )


async def recompute_landmarks(conn: Any, property_id: UUID, radius_m: int = 2000) -> None:
    await conn.execute("delete from property_landmarks where property_id = $1", property_id)
    await conn.execute(
        """
        insert into property_landmarks (property_id, landmark_id, distance_m)
        select p.property_id, lm.landmark_id, ST_Distance(lm.location, p.location)::int
        from properties p join landmarks lm on ST_DWithin(lm.location, p.location, $2)
        where p.property_id = $1
        """,
        property_id,
        radius_m,
    )


async def replace_amenities(conn: Any, property_id: UUID, amenity_ids: list[int]) -> None:
    await conn.execute("delete from property_amenities where property_id = $1", property_id)
    if amenity_ids:
        await conn.execute(
            "insert into property_amenities (property_id, amenity_id) "
            "select $1, x from unnest($2::smallint[]) x on conflict do nothing",
            property_id,
            amenity_ids,
        )


async def copy_host_restrictions(conn: Any, listing_id: UUID, host_id: UUID) -> None:
    cols = ", ".join(RESTRICTION_COLS)
    result = await conn.execute(
        f"insert into listing_restrictions (listing_id, {cols}) "
        f"select $1, {cols} from host_tenant_preferences where host_id = $2",
        listing_id,
        host_id,
    )
    if result.endswith(" 0"):
        await conn.execute("insert into listing_restrictions (listing_id) values ($1)", listing_id)


async def media_rows(db: SupabaseHandler, property_id: UUID) -> list[dict[str, Any]]:
    return await db.fetch(
        """
        select media_id, storage_path, is_cover, caption, sort_order from property_media
        where property_id = $1 order by is_cover desc, sort_order, uploaded_at
        """,
        property_id,
    )


async def media_owner(db: SupabaseHandler, media_id: UUID) -> dict[str, Any] | None:
    return await db.fetchrow(
        """
        select pm.media_id, pm.property_id, pm.storage_path, pm.is_cover, p.host_id
        from property_media pm join properties p on p.property_id = pm.property_id
        where pm.media_id = $1
        """,
        media_id,
    )


async def interested_tenants(
    db: SupabaseHandler, listing_id: UUID, host_id: UUID
) -> list[dict[str, Any]]:
    return await db.fetch(
        """
        with signals as (
          select tenant_id as uid, true as inquired, false as favorited, 0 as views,
                 max(created_at) as at from inquiries where listing_id = $1 group by tenant_id
          union all
          select tenant_id, false, true, 0, max(created_at)
            from favorite_listings where listing_id = $1 group by tenant_id
          union all
          select user_id, false, false, count(*)::int, max(occurred_at)
            from listing_events
            where listing_id = $1 and user_id is not null
              and event_type in ('view', 'contact', 'save')
            group by user_id
        )
        select s.uid as user_id, coalesce(u.display_name, u.full_name) as name,
               bool_or(s.inquired) as inquired, bool_or(s.favorited) as favorited,
               sum(s.views)::int as views, max(s.at) as last_activity
        from signals s
        join tenants t on t.user_id = s.uid
        join users u on u.id = s.uid
        where u.account_status in ('active', 'warned')
          and not exists (select 1 from user_blocks b
                          where (b.blocker_id = $2 and b.blocked_id = s.uid)
                             or (b.blocker_id = s.uid and b.blocked_id = $2))
        group by s.uid, u.display_name, u.full_name
        order by max(s.at) desc nulls last
        limit 100
        """,
        listing_id,
        host_id,
    )


async def expire_stale(db: SupabaseHandler) -> dict[str, int]:
    """Freshness rules: >30 days unverified -> possibly_outdated; expired or >60 days -> expired."""
    outdated = await db.execute(
        "update listings set freshness_status = 'possibly_outdated' "
        "where deleted_at is null and freshness_status = 'active' "
        "and coalesce(last_verified_at, collected_at) < now() - interval '30 days'"
    )
    expired = await db.execute(
        "update listings set freshness_status = 'expired' "
        "where deleted_at is null and freshness_status <> 'expired' "
        "and (expires_at < now() "
        "or coalesce(last_verified_at, collected_at) < now() - interval '60 days')"
    )
    return {
        "outdated": int(outdated.rsplit(" ", 1)[-1]),
        "expired": int(expired.rsplit(" ", 1)[-1]),
    }
