"""Component scorers + WEIGHTS. Implemented in I9."""

from __future__ import annotations

from typing import Any

WEIGHTS: dict[str, float] = dict(
    budget=0.25,
    area=0.20,
    behavior=0.15,
    size=0.10,
    type=0.10,
    amenities=0.10,
    furnishing=0.05,
    reputation=0.05,
)


def score(tenant_ctx: dict[str, Any], listing_row: dict[str, Any]) -> tuple[float, dict[str, Any]]:
    raise NotImplementedError("I9: score(tenant, listing) -> (0..100, breakdown)")
