"""Map data: markers, area GeoJSON and heatmap points. All filtering comes from ListingFilter."""

from __future__ import annotations

from typing import Any, Literal

from app.modules.browse.filters import MARKER_SELECT, ListingFilter, listing_query
from app.modules.map import repo
from app.modules.map.schemas import (
    Feature,
    FeatureCollection,
    HeatPoint,
    Marker,
    MarkersResponse,
)
from app.supabase_handler.handler import SupabaseHandler

MAX_MARKERS = 500
MAX_HEAT_POINTS = 2000


async def markers(db: SupabaseHandler, f: ListingFilter, viewer: dict[str, Any]) -> MarkersResponse:
    sql, params = listing_query(f, viewer, MARKER_SELECT, limit=MAX_MARKERS + 1)
    rows = await db.fetch(sql, *params)
    return MarkersResponse(
        markers=[Marker.model_validate(r) for r in rows[:MAX_MARKERS]],
        truncated=len(rows) > MAX_MARKERS,
    )


async def areas_geojson(db: SupabaseHandler) -> FeatureCollection:
    features = []
    for row in await repo.area_features(db):
        geometry = row.pop("geometry")
        features.append(Feature(geometry=geometry, properties=row))
    return FeatureCollection(features=features)


async def heatmap(
    db: SupabaseHandler,
    f: ListingFilter,
    viewer: dict[str, Any],
    metric: Literal["density", "rent"],
) -> list[HeatPoint]:
    select = "v.latitude as lat, v.longitude as lng, v.monthly_rent::float as rent"
    sql, params = listing_query(f, viewer, select, order=False, limit=MAX_HEAT_POINTS)
    rows = await db.fetch(sql, *params)
    if metric == "density":
        return [HeatPoint(lat=r["lat"], lng=r["lng"], weight=1.0) for r in rows]
    top = max((r["rent"] for r in rows), default=1.0) or 1.0
    return [HeatPoint(lat=r["lat"], lng=r["lng"], weight=round(r["rent"] / top, 4)) for r in rows]
