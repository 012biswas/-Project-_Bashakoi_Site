"""Rule-based tenant <-> listing scoring. Pure functions, no database, no ML.

Each component returns a value in 0..1, or ``None`` when it does not apply (the tenant gave no
preference, or there is no behaviour data yet). Applicable weights are renormalised to sum to 1.
The ``behavior`` component is an empty seam: assign ``behavior_component`` to plug in a model.
"""

from __future__ import annotations

import math
from collections.abc import Callable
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

BUDGET_OVERSHOOT = 0.30  # score decays to 0 at +30% over the maximum budget
AREA_DECAY_KM = 10.0
FURNISHING_ORDER = {"unfurnished": 0, "semi_furnished": 1, "furnished": 2}

# Future ML hook: (tenant_ctx, listing_row) -> 0..1 or None. Left unset on purpose.
behavior_component: Callable[[dict[str, Any], dict[str, Any]], float | None] | None = None


def _clip(x: float) -> float:
    return max(0.0, min(1.0, x))


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 6371.0 * 2 * math.asin(math.sqrt(a))


def budget_score(t: dict[str, Any], row: dict[str, Any]) -> float | None:
    lo, hi, rent = t.get("budget_min"), t.get("budget_max"), row["monthly_rent"]
    if lo is None and hi is None:
        return None
    if hi is not None and rent > hi:
        return _clip(1 - (rent - hi) / (hi * BUDGET_OVERSHOOT)) if hi > 0 else 0.0
    if lo is not None and rent < lo:
        return 0.9  # cheaper than planned is fine, just slightly less "on target"
    return 1.0


def area_score(t: dict[str, Any], row: dict[str, Any]) -> float | None:
    areas = t.get("preferred_area_ids") or []
    if not areas:
        return None
    if row.get("area_id") in areas:
        return 1.0
    lat, lng = row.get("latitude"), row.get("longitude")
    centroids = t.get("preferred_centroids") or []
    if lat is None or lng is None or not centroids:
        return 0.0
    nearest = min(haversine_km(lat, lng, c_lat, c_lng) for c_lat, c_lng in centroids)
    return _clip(1 - nearest / AREA_DECAY_KM)


def size_score(t: dict[str, Any], row: dict[str, Any]) -> float | None:
    parts: list[float] = []
    min_bed, bed = t.get("min_bedrooms"), row.get("bedrooms")
    if min_bed is not None and bed is not None:
        parts.append(1.0 if bed >= min_bed else _clip(1 - 0.5 * (min_bed - bed)))
    lo, hi, size = t.get("min_size_sqft"), t.get("max_size_sqft"), row.get("size_sqft")
    if size and (lo or hi):
        if lo and size < lo:
            parts.append(_clip(size / lo))
        elif hi and size > hi:
            parts.append(_clip(hi / size))
        else:
            parts.append(1.0)
    return sum(parts) / len(parts) if parts else None


def type_score(t: dict[str, Any], row: dict[str, Any]) -> float | None:
    types = t.get("preferred_type_codes") or []
    return None if not types else (1.0 if row.get("property_type") in types else 0.0)


def amenities_score(t: dict[str, Any], row: dict[str, Any]) -> float | None:
    wanted = set(t.get("preferred_amenity_codes") or [])
    if not wanted:
        return None
    return len(wanted & set(row.get("amenity_codes") or [])) / len(wanted)


def furnishing_score(t: dict[str, Any], row: dict[str, Any]) -> float | None:
    want, have = t.get("furnishing"), row.get("furnishing")
    if want is None or have is None:
        return None
    gap = abs(FURNISHING_ORDER[want] - FURNISHING_ORDER[have])
    return {0: 1.0, 1: 0.5}.get(gap, 0.0)


def reputation_score(t: dict[str, Any], row: dict[str, Any]) -> float | None:
    rating = row.get("host_rating")
    return 0.5 if rating is None else _clip((rating - 1) / 4)


def _behavior(t: dict[str, Any], row: dict[str, Any]) -> float | None:
    return behavior_component(t, row) if behavior_component else None


COMPONENTS: dict[str, Callable[[dict[str, Any], dict[str, Any]], float | None]] = {
    "budget": budget_score,
    "area": area_score,
    "behavior": _behavior,
    "size": size_score,
    "type": type_score,
    "amenities": amenities_score,
    "furnishing": furnishing_score,
    "reputation": reputation_score,
}


def score(tenant_ctx: dict[str, Any], listing_row: dict[str, Any]) -> tuple[float, dict[str, Any]]:
    """Return (0..100, breakdown). Callers must apply the compatibility hard filter first."""
    values = {name: fn(tenant_ctx, listing_row) for name, fn in COMPONENTS.items()}
    active = {n: v for n, v in values.items() if v is not None}
    total_weight = sum(WEIGHTS[n] for n in active)
    if total_weight == 0:
        return 0.0, {}
    breakdown = {
        n: {"score": round(v, 3), "weight": round(WEIGHTS[n] / total_weight, 3)}
        for n, v in active.items()
    }
    total = sum(WEIGHTS[n] * v for n, v in active.items()) / total_weight
    return round(100 * total, 2), breakdown
