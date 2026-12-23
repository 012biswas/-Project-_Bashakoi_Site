"""Pydantic schemas for users: profile, settings, preferences, blocks, dashboard."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

ThemeMode = Literal["light", "dark", "device"]
LanguageCode = Literal["en", "bn"]
GenderType = Literal["male", "female", "other", "undisclosed"]
OccupationType = Literal["student", "working_professional", "other"]
HouseholdType = Literal["bachelor", "family", "couple"]
ProviderType = Literal["owner", "manager", "authorized_representative"]
FurnishingType = Literal["unfurnished", "semi_furnished", "furnished"]
GenderPolicy = Literal["any", "male_only", "female_only"]


class ProfileResponse(BaseModel):
    id: UUID
    role: str
    full_name: str
    display_name: str | None = None
    phone: str | None = None
    bio: str | None = None
    avatar_url: str | None = None
    # Tenant fields
    gender: GenderType | None = None
    occupation: OccupationType | None = None
    household_type: HouseholdType | None = None
    household_size: int | None = None
    has_children: bool | None = None
    has_pets: bool | None = None
    smokes: bool | None = None
    # Host fields
    provider_type: ProviderType | None = None
    verification_status: str | None = None


class ProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=120)
    display_name: str | None = Field(default=None, max_length=120)
    phone: str | None = Field(default=None, max_length=20)
    bio: str | None = Field(default=None, max_length=500)
    # Tenant fields
    gender: GenderType | None = None
    occupation: OccupationType | None = None
    household_type: HouseholdType | None = None
    household_size: int | None = Field(default=None, ge=1, le=20)
    has_children: bool | None = None
    has_pets: bool | None = None
    smokes: bool | None = None
    # Host fields
    provider_type: ProviderType | None = None


class SettingsResponse(BaseModel):
    theme: ThemeMode = "device"
    language: LanguageCode = "en"
    email_notifications: bool = True
    push_notifications: bool = True


class SettingsUpdate(BaseModel):
    theme: ThemeMode | None = None
    language: LanguageCode | None = None
    email_notifications: bool | None = None
    push_notifications: bool | None = None


class TenantPreferences(BaseModel):
    budget_min: float | None = Field(default=None, ge=0)
    budget_max: float | None = Field(default=None, ge=0)
    min_bedrooms: int | None = Field(default=None, ge=0, le=20)
    min_bathrooms: int | None = Field(default=None, ge=0, le=20)
    min_size_sqft: int | None = Field(default=None, gt=0)
    max_size_sqft: int | None = Field(default=None, gt=0)
    furnishing: FurnishingType | None = None
    requires_rent_freeze: bool = False
    min_host_reputation: float | None = Field(default=None, ge=1, le=5)
    area_ids: list[int] = []
    type_ids: list[int] = []
    amenity_ids: list[int] = []


class HostPreferences(BaseModel):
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


class PreferencesPayload(BaseModel):
    """Exactly one side is filled, matching the caller's role."""

    tenant: TenantPreferences | None = None
    host: HostPreferences | None = None


class BlockCreate(BaseModel):
    user_id: UUID


class BlockedUser(BaseModel):
    user_id: UUID
    name: str
    created_at: datetime


class PersonProfile(BaseModel):
    """Tier-limited public view; fields beyond the tier are simply absent."""

    id: UUID
    role: str
    name: str
    avatar_url: str | None = None
    bio: str | None = None
    is_verified: bool | None = None
    rating: float | None = None
    rating_count: int | None = None
    # present only at higher tiers
    occupation: str | None = None
    household_type: str | None = None
    has_pets: bool | None = None
    has_children: bool | None = None
    smokes: bool | None = None
    gender: str | None = None
    household_size: int | None = None
    phone: str | None = None
    match_pct: float | None = None


class DashboardInquiry(BaseModel):
    inquiry_id: UUID
    listing_id: UUID
    listing_title: str
    status: str
    created_at: datetime


class DashboardRecommendation(BaseModel):
    listing_id: UUID
    title: str
    monthly_rent: float
    area_name: str | None = None
    match_pct: float | None = None


class DashboardResponse(BaseModel):
    role: str
    counts: dict[str, int] = {}
    recent_inquiries: list[DashboardInquiry] = []
    top_recommendations: list[DashboardRecommendation] = []
    extras: dict[str, Any] = {}
