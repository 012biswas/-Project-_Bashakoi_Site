"""HTTP routes for bookings and tenancies."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends

from app.core.deps import current_user, get_db
from app.modules.privilege.schemas import Cap
from app.modules.privilege.service import require
from app.modules.transactions import service
from app.modules.transactions.schemas import (
    BookingAction,
    BookingCreate,
    BookingItem,
    HandoverRequest,
    TenancyItem,
)
from app.supabase_handler.handler import SupabaseHandler

router = APIRouter(tags=["transactions"])

Db = Annotated[SupabaseHandler, Depends(get_db)]
User = Annotated[dict[str, Any], Depends(current_user)]
Tenant = Annotated[dict[str, Any], Depends(require(Cap.BOOKING_CREATE))]
Host = Annotated[dict[str, Any], Depends(require(Cap.BOOKING_MANAGE))]


@router.post(
    "/listings/{listing_id}/bookings", response_model=BookingItem, operation_id="bookings_create"
)
async def create_booking(
    listing_id: UUID, body: BookingCreate, user: Tenant, db: Db
) -> BookingItem:
    return await service.create_booking(db, user["id"], listing_id, body)


@router.patch("/bookings/{booking_id}", response_model=BookingItem, operation_id="bookings_act")
async def act(booking_id: UUID, body: BookingAction, user: User, db: Db) -> BookingItem:
    return await service.act_on_booking(db, user["id"], booking_id, body)


@router.post(
    "/bookings/{booking_id}/handover", response_model=TenancyItem, operation_id="bookings_handover"
)
async def handover(booking_id: UUID, body: HandoverRequest, user: Host, db: Db) -> TenancyItem:
    return await service.handover(db, user["id"], booking_id, body)


@router.post(
    "/tenancies/{tenancy_id}/end", response_model=TenancyItem, operation_id="tenancies_end"
)
async def end(tenancy_id: UUID, user: User, db: Db) -> TenancyItem:
    return await service.end_tenancy(db, user["id"], tenancy_id)


@router.get("/me/bookings", response_model=list[BookingItem], operation_id="bookings_mine")
async def my_bookings(user: User, db: Db) -> list[BookingItem]:
    return await service.my_bookings(db, user["id"])


@router.get("/me/tenancies", response_model=list[TenancyItem], operation_id="tenancies_mine")
async def my_tenancies(user: User, db: Db) -> list[TenancyItem]:
    return await service.my_tenancies(db, user["id"])
