"""Capability and visibility-tier constants."""

from enum import StrEnum


class Cap(StrEnum):
    LISTING_CREATE = "listing.create"
    LISTING_BROWSE = "listing.browse"
    LISTING_SAVE = "listing.save"
    TENANT_BROWSE = "tenant.browse"
    INQUIRY_SEND = "inquiry.send"
    BOOKING_CREATE = "booking.create"
    BOOKING_MANAGE = "booking.manage"
    RATE = "rating.create"
    ADMIN = "admin.*"


class Tier(StrEnum):
    PUBLIC = "public"
    MATCHED = "matched"
    CONNECTED = "connected"
    SELF = "self"
    ADMIN = "admin"


ROLE_CAPS: dict[str, set[Cap]] = {
    "tenant": {
        Cap.LISTING_BROWSE,
        Cap.LISTING_SAVE,
        Cap.INQUIRY_SEND,
        Cap.BOOKING_CREATE,
        Cap.RATE,
    },
    "host": {Cap.LISTING_BROWSE, Cap.LISTING_CREATE, Cap.BOOKING_MANAGE, Cap.RATE},
    "admin": {
        Cap.ADMIN,
        Cap.LISTING_BROWSE,
        Cap.LISTING_CREATE,
        Cap.INQUIRY_SEND,
        Cap.TENANT_BROWSE,
    },
}


def capabilities_for(role: str) -> list[str]:
    return sorted(cap.value for cap in ROLE_CAPS.get(role, set()))
