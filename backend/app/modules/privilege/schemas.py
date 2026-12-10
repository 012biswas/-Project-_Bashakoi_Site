"""Capability and tier constants."""

from enum import StrEnum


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


ROLE_CAPS: dict[str, set[Cap]] = {
    "tenant": {Cap.LISTING_BROWSE, Cap.INQUIRY_SEND},
    "host": {Cap.LISTING_BROWSE, Cap.LISTING_CREATE},
    "admin": {Cap.ADMIN, Cap.LISTING_BROWSE, Cap.LISTING_CREATE, Cap.INQUIRY_SEND},
}
