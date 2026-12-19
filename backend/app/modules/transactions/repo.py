"""SQL for bookings and tenancies."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.supabase_handler.handler import SupabaseHandler

_BOOKING_SELECT = """
select b.booking_id, b.listing_id, l.title as listing_title, b.tenant_id,
       coalesce(tu.display_name, tu.full_name) as tenant_name,
       p.host_id, coalesce(hu.display_name, hu.full_name) as host_name,
       b.status::text as status, b.hold_expires_at, b.note, b.created_at,
       (select t.tenancy_id from tenancies t where t.booking_id = b.booking_id) as tenancy_id
from bookings b
join listings l on l.listing_id = b.listing_id
join properties p on p.property_id = l.property_id
join users tu on tu.id = b.tenant_id
left join users hu on hu.id = p.host_id
"""

_TENANCY_SELECT = """
select t.tenancy_id, t.listing_id, l.title as listing_title, t.tenant_id,
       coalesce(tu.display_name, tu.full_name) as tenant_name,
       p.host_id, coalesce(hu.display_name, hu.full_name) as host_name,
       t.handover_date, t.lease_end_date, t.agreed_monthly_rent::float as agreed_monthly_rent,
       t.rent_frozen, t.status::text as status, t.settled_at, t.ended_at
from tenancies t
join listings l on l.listing_id = t.listing_id
join properties p on p.property_id = l.property_id
join users tu on tu.id = t.tenant_id
left join users hu on hu.id = p.host_id
"""


async def bookable_listing(db: SupabaseHandler, listing_id: UUID) -> dict[str, Any] | None:
    return await db.fetchrow(
        """
        select l.listing_id, l.title, l.monthly_rent::float as monthly_rent, p.host_id
        from available_listings al
        join listings l on l.listing_id = al.listing_id and l.deleted_at is null
        join properties p on p.property_id = l.property_id
        where al.listing_id = $1
        """,
        listing_id,
    )


async def is_compatible(db: SupabaseHandler, tenant_id: UUID, listing_id: UUID) -> bool:
    return bool(await db.fetchval("select fn_is_compatible($1, $2)", tenant_id, listing_id))


async def insert_booking(
    conn: Any, listing_id: UUID, tenant_id: UUID, hours: int, note: str | None
) -> UUID:
    return await conn.fetchval(
        "insert into bookings (listing_id, tenant_id, hold_expires_at, note) "
        "values ($1, $2, now() + make_interval(hours => $3), $4) returning booking_id",
        listing_id,
        tenant_id,
        hours,
        note,
    )


async def get_booking(db: SupabaseHandler, booking_id: UUID) -> dict[str, Any] | None:
    return await db.fetchrow(_BOOKING_SELECT + " where b.booking_id = $1", booking_id)


async def set_booking_status(conn: Any, booking_id: UUID, status: str) -> None:
    await conn.execute(
        "update bookings set status = $2::booking_status where booking_id = $1", booking_id, status
    )


async def list_bookings(db: SupabaseHandler, user_id: UUID) -> list[dict[str, Any]]:
    return await db.fetch(
        _BOOKING_SELECT + " where b.tenant_id = $1 or p.host_id = $1 order by b.created_at desc",
        user_id,
    )


async def create_tenancy(
    conn: Any, booking: dict[str, Any], handover: Any, lease_end: Any, rent: float, frozen: bool
) -> UUID:
    return await conn.fetchval(
        """
        insert into tenancies (listing_id, tenant_id, booking_id, handover_date, lease_end_date,
                               agreed_monthly_rent, rent_frozen)
        values ($1, $2, $3, coalesce($4, current_date), $5, $6, $7) returning tenancy_id
        """,
        booking["listing_id"],
        booking["tenant_id"],
        booking["booking_id"],
        handover,
        lease_end,
        rent,
        frozen,
    )


async def mark_occupied(conn: Any, listing_id: UUID, tenancy_id: UUID, handover: Any) -> None:
    await conn.execute(
        "insert into occupied_listings (listing_id, tenancy_id, occupied_since) "
        "values ($1, $2, coalesce($3, current_date))",
        listing_id,
        tenancy_id,
        handover,
    )


async def get_tenancy(db: SupabaseHandler, tenancy_id: UUID) -> dict[str, Any] | None:
    return await db.fetchrow(_TENANCY_SELECT + " where t.tenancy_id = $1", tenancy_id)


async def list_tenancies(db: SupabaseHandler, user_id: UUID) -> list[dict[str, Any]]:
    return await db.fetch(
        _TENANCY_SELECT + " where t.tenant_id = $1 or p.host_id = $1 order by t.created_at desc",
        user_id,
    )


async def end_tenancy(conn: Any, tenancy_id: UUID) -> None:
    await conn.execute(
        "update tenancies set status = 'ended', ended_at = now() where tenancy_id = $1", tenancy_id
    )


async def reopen_listing(conn: Any, listing_id: UUID) -> None:
    await conn.execute("insert into available_listings (listing_id) values ($1)", listing_id)


async def expire_held_bookings(db: SupabaseHandler) -> int:
    result = await db.execute(
        "update bookings set status = 'expired' where status = 'held' and hold_expires_at < now()"
    )
    return int(result.rsplit(" ", 1)[-1])


async def settle_tenancies(db: SupabaseHandler, settle_days: int) -> int:
    result = await db.execute(
        "update tenancies set settled_at = now() where status = 'active' and settled_at is null "
        "and handover_date + $1::int <= current_date",
        settle_days,
    )
    return int(result.rsplit(" ", 1)[-1])
