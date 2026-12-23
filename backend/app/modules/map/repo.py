"""SQL for map areas. Markers and heatmap points reuse ``listing_query``."""

from __future__ import annotations

from typing import Any

from app.supabase_handler.handler import SupabaseHandler


async def area_features(db: SupabaseHandler) -> list[dict[str, Any]]:
    """Each area with its boundary (centroid point when no polygon is loaded) and latest stats."""
    return await db.fetch(
        """
        select a.area_id, a.name, a.name_bn,
               coalesce(ST_AsGeoJSON(a.boundary)::jsonb,
                        ST_AsGeoJSON(a.centroid::geometry)::jsonb) as geometry,
               s.snapshot_date, s.listing_count, s.avg_rent::float as avg_rent,
               s.median_rent::float as median_rent, s.avg_rent_per_sqft::float as avg_rent_per_sqft
        from areas a
        left join lateral (
            select * from area_rental_stats r where r.area_id = a.area_id
            order by r.snapshot_date desc limit 1) s on true
        where a.boundary is not null or a.centroid is not null
        order by a.name
        """
    )
