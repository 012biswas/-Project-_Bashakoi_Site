"""Pydantic schemas for browse, favorites, saved searches and notifications."""

from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.modules.listings.schemas import Restrictions
from app.modules.users.schemas import PersonProfile


class ListingCard(BaseModel):
    listing_id: UUID
    title: str
    monthly_rent: float
    property_type: str | None = None
    bedrooms: int | None = None
    bathrooms: int | None = None
    size_sqft: int | None = None
    area_id: int | None = None
    area_name: str | None = None
    host_id: UUID | None = None
    host_name: str | None = None
    host_rating: float | None = None
    verification_status: str | None = None
    freshness_status: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    match_pct: float | None = None
    is_favorite: bool = False
    cover_url: str | None = None


class ListingPage(BaseModel):
    items: list[ListingCard]
    total: int
    page: int
    page_size: int


class HostBrief(BaseModel):
    id: UUID
    name: str
    avatar_url: str | None = None
    rating: float | None = None
    rating_count: int | None = None
    is_verified: bool | None = None


class NearbyLandmark(BaseModel):
    name: str
    landmark_type: str
    distance_m: int


class ListingDetail(ListingCard):
    description: str | None = None
    address_line: str | None = None
    state: str = "available"
    expected_available_date: date | None = None
    balconies: int | None = None
    floor_number: int | None = None
    total_floors: int | None = None
    furnishing: str | None = None
    facing: str | None = None
    gas_supply: str | None = None
    security_deposit: float | None = None
    service_charge: float | None = None
    utilities_included: bool = False
    rent_negotiable: bool = False
    contact_name: str | None = None
    contact_phone: str | None = None  # only for unclaimed (public-source) listings
    # provenance
    source_type: str | None = None
    source_reference: str | None = None
    source_url: str | None = None
    collected_at: datetime | None = None
    last_verified_at: datetime | None = None
    restrictions: Restrictions | None = None
    amenities: list[str] = []
    landmarks: list[NearbyLandmark] = []
    media: list[str] = []
    host: HostBrief | None = None
    breakdown: dict[str, Any] | None = None


class EventCreate(BaseModel):
    type: Literal["view", "compare", "map_click", "dwell"]
    dwell_seconds: int | None = Field(default=None, ge=0, le=86400)
    session_id: str | None = Field(default=None, max_length=64)


class HostSummary(BaseModel):
    id: UUID
    name: str
    avatar_url: str | None = None
    is_verified: bool | None = None
    rating: float | None = None
    rating_count: int | None = None
    active_listings: int = 0


class HostPage(BaseModel):
    items: list[HostSummary]
    total: int
    page: int
    page_size: int


class HostDetail(BaseModel):
    profile: PersonProfile
    listings: list[ListingCard]


class SavedSearchCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    filters: dict[str, Any] = {}
    notify_on_match: bool = True


class SavedSearchUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    filters: dict[str, Any] | None = None
    notify_on_match: bool | None = None


class SavedSearch(BaseModel):
    search_id: UUID
    name: str
    filters: dict[str, Any]
    notify_on_match: bool
    created_at: datetime


class NotificationItem(BaseModel):
    notification_id: UUID
    type: str
    title: str
    body: str | None = None
    payload: dict[str, Any] | None = None
    is_read: bool
    created_at: datetime


class NotificationPage(BaseModel):
    items: list[NotificationItem]
    total: int
    unread: int
    page: int
    page_size: int


class MarkRead(BaseModel):
    ids: list[UUID] | None = None  # None = mark everything read
