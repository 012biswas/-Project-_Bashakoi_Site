"""Pydantic schemas for host listing management."""

from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

ListingState = Literal["draft", "available", "upcoming", "occupied"]
TargetState = Literal["available", "upcoming", "occupied"]


class AreaRef(BaseModel):
    area_id: int
    name: str


class PropertyTypeRef(BaseModel):
    type_id: int
    code: str
    name: str


class ReferenceData(BaseModel):
    areas: list[AreaRef]
    property_types: list[PropertyTypeRef]


class ListingCreate(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    description: str | None = Field(default=None, max_length=2000)
    monthly_rent: float = Field(gt=0)
    type_id: int
    area_id: int | None = None
    address_line: str = Field(min_length=3, max_length=300)
    bedrooms: int = Field(ge=0, le=20)
    bathrooms: int = Field(ge=0, le=20)
    size_sqft: int | None = Field(default=None, gt=0)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)


class HostListingItem(BaseModel):
    listing_id: UUID
    property_id: UUID
    title: str
    monthly_rent: float
    state: ListingState
    area_name: str | None = None
    property_type: str | None = None
    bedrooms: int | None = None
    bathrooms: int | None = None
    cover_url: str | None = None


class HostListingDetail(HostListingItem):
    description: str | None = None
    type_id: int
    area_id: int | None = None
    address_line: str
    size_sqft: int | None = None
    media: list[str] = []


class ListingUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=160)
    description: str | None = Field(default=None, max_length=2000)
    monthly_rent: float | None = Field(default=None, gt=0)
    type_id: int | None = None
    area_id: int | None = None
    address_line: str | None = Field(default=None, min_length=3, max_length=300)
    bedrooms: int | None = Field(default=None, ge=0, le=20)
    bathrooms: int | None = Field(default=None, ge=0, le=20)
    size_sqft: int | None = Field(default=None, gt=0)


class StateChangeRequest(BaseModel):
    to: TargetState
    expected_available_date: date | None = None


class MediaResponse(BaseModel):
    media_id: UUID
    storage_path: str
    url: str
    is_cover: bool
