"""Bookings (temporary hold), handover into a tenancy, and ending a tenancy."""

from __future__ import annotations

from uuid import UUID

from app.core.config import settings
from app.core.errors import Conflict, Forbidden, NotFound, Unprocessable, map_db_error
from app.core.events import BOOKING_CHANGED, LISTING_STATE_CHANGED, bus
from app.core.notifications import notify
from app.modules.transactions import repo
from app.modules.transactions.schemas import (
    BookingAction,
    BookingCreate,
    BookingItem,
    HandoverRequest,
    TenancyItem,
)
from app.modules.users.repo import is_blocked_either_way
from app.supabase_handler.handler import SupabaseHandler


async def create_booking(
    db: SupabaseHandler, tenant_id: UUID, listing_id: UUID, body: BookingCreate
) -> BookingItem:
    listing = await repo.bookable_listing(db, listing_id)
    if listing is None:
        raise NotFound("listing.not_available", "This listing is not available to book")
    host_id = listing["host_id"]
    if host_id is None:
        raise Unprocessable("booking.no_host", "This listing has no host to confirm a booking")
    if host_id == tenant_id:
        raise Unprocessable("booking.self", "You cannot book your own listing")
    if await is_blocked_either_way(db, tenant_id, host_id):
        raise Forbidden("booking.blocked", "You cannot book this listing")
    if not await repo.is_compatible(db, tenant_id, listing_id):
        raise Forbidden("booking.incompatible", "This listing's rules do not fit your profile")
    try:
        async with db.tx(tenant_id) as conn:
            booking_id = await repo.insert_booking(
                conn, listing_id, tenant_id, settings.hold_hours, body.note
            )
    except Exception as exc:
        raise map_db_error(exc) from exc
    item = await _item(db, booking_id)
    await _changed(db, item, "held", host_id)
    return item


async def _item(db: SupabaseHandler, booking_id: UUID) -> BookingItem:
    row = await repo.get_booking(db, booking_id)
    if row is None:
        raise NotFound("booking.not_found", "Booking not found")
    return BookingItem.model_validate(row)


async def _changed(db: SupabaseHandler, item: BookingItem, status: str, notify_user: UUID | None):
    payload = {"booking_id": item.booking_id, "listing_id": item.listing_id, "status": status}
    await bus.publish(BOOKING_CHANGED, payload)
    if notify_user:
        await notify(
            db,
            notify_user,
            "booking_update",
            f"Booking {status}",
            item.listing_title,
            {"booking_id": str(item.booking_id), "status": status},
        )


async def act_on_booking(
    db: SupabaseHandler, user_id: UUID, booking_id: UUID, body: BookingAction
) -> BookingItem:
    item = await _item(db, booking_id)
    is_host, is_tenant = item.host_id == user_id, item.tenant_id == user_id
    if not (is_host or is_tenant):
        raise Forbidden("booking.forbidden", "This is not your booking")
    if body.action == "confirm":
        if not is_host:
            raise Forbidden("booking.forbidden", "Only the host can confirm a booking")
        _require_status(item, {"held"})
        target = "confirmed"
    else:
        _require_status(item, {"held", "confirmed"})
        target = "cancelled"
    async with db.tx(user_id) as conn:
        await repo.set_booking_status(conn, booking_id, target)
    fresh = await _item(db, booking_id)
    await _changed(db, fresh, target, item.tenant_id if is_host else item.host_id)
    return fresh


def _require_status(item: BookingItem, allowed: set[str]) -> None:
    if item.status not in allowed:
        raise Conflict("booking.bad_state", f"This booking is already {item.status}")


async def handover(
    db: SupabaseHandler, host_id: UUID, booking_id: UUID, body: HandoverRequest
) -> TenancyItem:
    booking = await repo.get_booking(db, booking_id)
    if booking is None:
        raise NotFound("booking.not_found", "Booking not found")
    if booking["host_id"] != host_id:
        raise Forbidden("booking.forbidden", "Only the listing host can hand over")
    if booking["status"] != "confirmed":
        raise Conflict("booking.bad_state", "Confirm the booking before handing over")
    rent = body.agreed_monthly_rent or await db.fetchval(
        "select monthly_rent::float from listings where listing_id = $1", booking["listing_id"]
    )
    try:
        async with db.tx(host_id) as conn:
            tenancy_id = await repo.create_tenancy(
                conn, booking, body.handover_date, body.lease_end_date, rent, body.rent_frozen
            )
            await repo.set_booking_status(conn, booking_id, "completed")
            await repo.mark_occupied(conn, booking["listing_id"], tenancy_id, body.handover_date)
    except Exception as exc:
        raise map_db_error(exc) from exc
    item = await _item(db, booking_id)
    await _changed(db, item, "completed", booking["tenant_id"])
    await bus.publish(
        LISTING_STATE_CHANGED,
        {
            "listing_id": booking["listing_id"],
            "host_id": host_id,
            "from": "available",
            "to": "occupied",
        },
    )
    return TenancyItem.model_validate(await repo.get_tenancy(db, tenancy_id))


async def end_tenancy(db: SupabaseHandler, user_id: UUID, tenancy_id: UUID) -> TenancyItem:
    row = await repo.get_tenancy(db, tenancy_id)
    if row is None:
        raise NotFound("tenancy.not_found", "Tenancy not found")
    if user_id not in (row["host_id"], row["tenant_id"]):
        raise Forbidden("tenancy.forbidden", "This is not your tenancy")
    if row["status"] != "active":
        raise Conflict("tenancy.bad_state", "This tenancy has already ended")
    async with db.tx(user_id) as conn:
        await repo.end_tenancy(conn, tenancy_id)
        await repo.reopen_listing(conn, row["listing_id"])
    await bus.publish(
        LISTING_STATE_CHANGED,
        {
            "listing_id": row["listing_id"],
            "host_id": row["host_id"],
            "from": "occupied",
            "to": "available",
        },
    )
    return TenancyItem.model_validate(await repo.get_tenancy(db, tenancy_id))


async def my_bookings(db: SupabaseHandler, user_id: UUID) -> list[BookingItem]:
    return [BookingItem.model_validate(r) for r in await repo.list_bookings(db, user_id)]


async def my_tenancies(db: SupabaseHandler, user_id: UUID) -> list[TenancyItem]:
    return [TenancyItem.model_validate(r) for r in await repo.list_tenancies(db, user_id)]


async def expire_bookings(db: SupabaseHandler) -> int:
    return await repo.expire_held_bookings(db)


async def mark_settled_tenancies(db: SupabaseHandler) -> int:
    return await repo.settle_tenancies(db, settings.settle_days)
