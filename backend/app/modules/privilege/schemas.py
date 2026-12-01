"""Capability and tier constants. Full ROLE_CAPS land in I1."""

from enum import StrEnum

from pydantic import BaseModel


class Cap(StrEnum):
    LISTING_CREATE = "listing.create"
    LISTING_BROWSE = "listing.browse"
    TENANT_BROWSE = "tenant.browse"
    INQUIRY_SEND = "inquiry.send"
    RATE = "rating.create"
    ADMIN = "admin.*"


class Tier(StrEnum):
    PUBLIC = "public"
    MATCHED = "matched"
    CONNECTED = "connected"
    SELF = "self"
    ADMIN = "admin"


# Filled in I1
ROLE_CAPS: dict[str, set[Cap]] = {
    "tenant": set(),
    "host": set(),
    "admin": set(),
}


class Placeholder(BaseModel):
    pass
