"""Recommendation refresh + rent estimate. Implemented in I9."""

from __future__ import annotations

from typing import Any
from uuid import UUID


async def refresh_for_tenant(tenant_id: UUID) -> None:
    raise NotImplementedError("I9: refresh_for_tenant")


async def refresh_for_listing(listing_id: UUID) -> None:
    raise NotImplementedError("I9: refresh_for_listing")


async def rent_estimate(features: dict[str, Any]) -> tuple[float, float, float]:
    raise NotImplementedError("I9: rent_estimate -> (estimate, lower, upper)")
