"""Pydantic schemas for users (profile & settings)."""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

ThemeMode = Literal["light", "dark", "device"]
LanguageCode = Literal["en", "bn"]
GenderType = Literal["male", "female", "other", "undisclosed"]
OccupationType = Literal["student", "working_professional", "other"]
HouseholdType = Literal["bachelor", "family", "couple"]
ProviderType = Literal["owner", "manager", "authorized_representative"]


class ProfileResponse(BaseModel):
    id: UUID
    role: str
    full_name: str
    display_name: str | None = None
    phone: str | None = None
    bio: str | None = None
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
