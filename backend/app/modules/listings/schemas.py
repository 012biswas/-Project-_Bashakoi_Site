"""Pydantic schemas for host listing management and reference data."""

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

ListingState = Literal["draft", "available", "upcoming", "occupied"]
TargetState = Literal["available", "upcoming", "occupied"]
FurnishingType = Literal["unfurnished", "semi_furnished", "furnished"]
FacingType = Literal[
    "north", "south", "east", "west", "north_east", "north_west", "south_east", "south_west"
]
GasType = Literal["pipeline", "cylinder", "none"]
GenderPolicy = Literal["any", "male_only", "female_only"]


class AreaRef(BaseModel):
    area_id: int
    name: str
    name_bn: str | None = None


class PropertyTypeRef(BaseModel):
    type_id: int
    code: str
    name: str
    name_bn: str | None = None


class AmenityRef(BaseModel):
    amenity_id: int
    code: str
    name: str
    category: str | None = None


class LandmarkRef(BaseModel):
    landmark_id: int
    name: str
    landmark_type: str
    area_id: int | None = None


class RatingDimensionRef(BaseModel):
    dimension_id: int
    code: str
    name: str
    applies_to: str


class ReferenceData(BaseModel):
    areas: list[AreaRef]
    property_types: list[PropertyTypeRef]
    amenities: list[AmenityRef] = []
    landmarks: list[LandmarkRef] = []
    rating_dimensions: list[RatingDimensionRef] = []


class Restrictions(BaseModel):
    gender_policy: GenderPolicy = "any"
    family_allowed: bool = True
    bachelor_allowed: bool = True
    couples_allowed: bool = True
    students_allowed: bool = True
    professionals_allowed: bool = True
    pets_allowed: bool = False
    children_allowed: bool = True
    smoking_allowed: bool = False
    rent_freeze_allowed: bool = False
    min_tenant_reputation: float | None = Field(default=None, ge=1, le=5)


class ListingCreate(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    description: str | None = Field(default=None, max_length=2000)
    monthly_rent: float = Field(gt=0)
    security_deposit: float | None = Field(default=None, ge=0)
    service_charge: float | None = Field(default=None, ge=0)
    utilities_included: bool = False
    rent_negotiable: bool = False
    contact_name: str | None = Field(default=None, max_length=120)
    contact_phone: str | None = Field(default=None, max_length=20)
    contact_email: str | None = Field(default=None, max_length=120)
    type_id: int
    area_id: int | None = None
    address_line: str = Field(min_length=3, max_length=300)
    bedrooms: int = Field(ge=0, le=20)
    bathrooms: int = Field(ge=0, le=20)
    balconies: int = Field(default=0, ge=0, le=10)
    size_sqft: int | None = Field(default=None, gt=0)
    floor_number: int | None = None
    total_floors: int | None = Field(default=None, gt=0)
    unit_label: str | None = Field(default=None, max_length=40)
    furnishing: FurnishingType = "unfurnished"
    facing: FacingType | None = None
    gas_supply: GasType | None = None
    year_built: int | None = Field(default=None, ge=1800, le=2100)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    amenity_ids: list[int] = []
    restrictions: Restrictions | None = None  # None = copy host defaults


class ListingUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=160)
    description: str | None = Field(default=None, max_length=2000)
    monthly_rent: float | None = Field(default=None, gt=0)
    security_deposit: float | None = Field(default=None, ge=0)
    service_charge: float | None = Field(default=None, ge=0)
    utilities_included: bool | None = None
    rent_negotiable: bool | None = None
    contact_name: str | None = Field(default=None, max_length=120)
    contact_phone: str | None = Field(default=None, max_length=20)
    contact_email: str | None = Field(default=None, max_length=120)
    type_id: int | None = None
    area_id: int | None = None
    address_line: str | None = Field(default=None, min_length=3, max_length=300)
    bedrooms: int | None = Field(default=None, ge=0, le=20)
    bathrooms: int | None = Field(default=None, ge=0, le=20)
    balconies: int | None = Field(default=None, ge=0, le=10)
    size_sqft: int | None = Field(default=None, gt=0)
    floor_number: int | None = None
    total_floors: int | None = Field(default=None, gt=0)
    unit_label: str | None = Field(default=None, max_length=40)
    furnishing: FurnishingType | None = None
    facing: FacingType | None = None
    gas_supply: GasType | None = None
    year_built: int | None = Field(default=None, ge=1800, le=2100)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    amenity_ids: list[int] | None = None
    restrictions: Restrictions | None = None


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
    freshness_status: str | None = None
    verification_status: str | None = None


class HostListingDetail(HostListingItem):
    description: str | None = None
    type_id: int
    area_id: int | None = None
    address_line: str
    size_sqft: int | None = None
    security_deposit: float | None = None
    service_charge: float | None = None
    utilities_included: bool = False
    rent_negotiable: bool = False
    contact_name: str | None = None
    contact_phone: str | None = None
    contact_email: str | None = None
    balconies: int = 0
    floor_number: int | None = None
    total_floors: int | None = None
    unit_label: str | None = None
    furnishing: str | None = None
    facing: str | None = None
    gas_supply: str | None = None
    year_built: int | None = None
    latitude: float | None = None
    longitude: float | None = None
    amenity_ids: list[int] = []
    restrictions: Restrictions | None = None
    media: list[str] = []
    media_items: list["MediaResponse"] = []


class StateChangeRequest(BaseModel):
    to: TargetState
    expected_available_date: date | None = None


class StateChangeResponse(BaseModel):
    listing_id: UUID
    state: ListingState


class MediaResponse(BaseModel):
    media_id: UUID
    storage_path: str
    url: str
    is_cover: bool
    caption: str | None = None
    sort_order: int = 0


class MediaUpdate(BaseModel):
    caption: str | None = Field(default=None, max_length=200)
    is_cover: bool | None = None
    sort_order: int | None = None


class InterestedTenant(BaseModel):
    user_id: UUID
    name: str
    inquired: bool
    favorited: bool
    views: int
    last_activity: datetime | None = None


HostListingDetail.model_rebuild()
