"""Pydantic schemas for browse."""

from uuid import UUID

from pydantic import BaseModel


class ListingCard(BaseModel):
    listing_id: UUID
    title: str
    monthly_rent: float
    property_type: str | None = None
    bedrooms: int | None = None
    bathrooms: int | None = None
    area_name: str | None = None
    host_rating: float | None = None


class ListingPage(BaseModel):
    items: list[ListingCard]
    total: int
    page: int
    page_size: int
