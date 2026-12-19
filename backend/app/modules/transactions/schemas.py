"""Pydantic schemas for bookings and tenancies."""

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class BookingCreate(BaseModel):
    note: str | None = Field(default=None, max_length=500)


class BookingAction(BaseModel):
    action: Literal["confirm", "cancel"]


class HandoverRequest(BaseModel):
    handover_date: date | None = None
    lease_end_date: date | None = None
    agreed_monthly_rent: float | None = Field(default=None, gt=0)
    rent_frozen: bool = False


class BookingItem(BaseModel):
    booking_id: UUID
    listing_id: UUID
    listing_title: str
    tenant_id: UUID
    tenant_name: str
    host_id: UUID | None = None
    host_name: str | None = None
    status: str
    hold_expires_at: datetime
    note: str | None = None
    created_at: datetime
    tenancy_id: UUID | None = None


class TenancyItem(BaseModel):
    tenancy_id: UUID
    listing_id: UUID
    listing_title: str
    tenant_id: UUID
    tenant_name: str
    host_id: UUID | None = None
    host_name: str | None = None
    handover_date: date
    lease_end_date: date | None = None
    agreed_monthly_rent: float
    rent_frozen: bool
    status: str
    settled_at: datetime | None = None
    ended_at: datetime | None = None
