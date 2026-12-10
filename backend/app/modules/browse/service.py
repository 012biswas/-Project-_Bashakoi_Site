"""Available listings for the browse page with basic filters."""

from __future__ import annotations

from uuid import UUID

from app.core.errors import NotFound
from app.core.sqlbuilder import Sql
from app.modules.browse.schemas import ListingCard, ListingDetail, ListingPage
from app.modules.listings.service import MEDIA_BUCKET
from app.supabase_handler.handler import SupabaseHandler

_COLUMNS = (
    "v.listing_id, v.title, v.monthly_rent, v.property_type, "
    "v.bedrooms, v.bathrooms, v.area_name, v.host_rating"
)


def build_browse_filter(
    area_id: int | None = None,
    rent_min: float | None = None,
    rent_max: float | None = None,
    bedrooms_min: int | None = None,
    type_code: str | None = None,
) -> Sql:
    sql = Sql()
    if area_id is not None:
        sql.add("v.area_id = {}", area_id)
    if rent_min is not None:
        sql.add("v.monthly_rent >= {}", rent_min)
    if rent_max is not None:
        sql.add("v.monthly_rent <= {}", rent_max)
    if bedrooms_min is not None:
        sql.add("v.bedrooms >= {}", bedrooms_min)
    if type_code:
        sql.add("v.property_type = {}", type_code)
    return sql


async def list_listings(
    db: SupabaseHandler,
    page: int,
    page_size: int,
    area_id: int | None = None,
    rent_min: float | None = None,
    rent_max: float | None = None,
    bedrooms_min: int | None = None,
    type_code: str | None = None,
) -> ListingPage:
    flt = build_browse_filter(area_id, rent_min, rent_max, bedrooms_min, type_code)
    where = flt.where()
    total_row = await db.fetchrow(
        f"select count(*)::int as total from v_available_listings v {where}",
        *flt.params,
    )
    total = int(total_row["total"]) if total_row else 0

    limit_idx = len(flt.params) + 1
    offset_idx = len(flt.params) + 2
    offset = (page - 1) * page_size
    rows = await db.fetch(
        f"""
        select {_COLUMNS},
               coalesce(u.display_name, u.full_name) as host_name,
               (
                 select pm.storage_path from property_media pm
                 where pm.property_id = v.property_id
                 order by pm.is_cover desc, pm.sort_order asc, pm.uploaded_at asc
                 limit 1
               ) as cover_path
        from v_available_listings v
        left join users u on u.id = v.host_id
        {where}
        order by v.available_since desc nulls last, v.listing_id
        limit ${limit_idx} offset ${offset_idx}
        """,
        *flt.params,
        page_size,
        offset,
    )
    items: list[ListingCard] = []
    for row in rows:
        cover_url = await _signed(db, row.pop("cover_path", None))
        items.append(ListingCard.model_validate({**row, "cover_url": cover_url}))

    return ListingPage(items=items, total=total, page=page, page_size=page_size)


async def get_listing_detail(db: SupabaseHandler, listing_id: UUID) -> ListingDetail:
    row = await db.fetchrow(
        """
        select l.listing_id, l.title, l.description, l.monthly_rent,
               pt.code as property_type, p.bedrooms, p.bathrooms, p.size_sqft,
               p.address_line, p.property_id, p.host_id,
               a.name as area_name,
               coalesce(u.display_name, u.full_name) as host_name,
               ur.weighted_avg as host_rating
        from listings l
        join properties p on p.property_id = l.property_id
        join property_types pt on pt.type_id = p.type_id
        left join areas a on a.area_id = p.area_id
        left join users u on u.id = p.host_id
        left join user_reputation ur on ur.user_id = p.host_id
        where l.listing_id = $1 and l.deleted_at is null
        """,
        listing_id,
    )
    if row is None:
        raise NotFound("listing.not_found", "Listing not found")

    media_rows = await db.fetch(
        """
        select storage_path from property_media
        where property_id = $1
        order by is_cover desc, sort_order asc, uploaded_at asc
        """,
        row.pop("property_id"),
    )
    media_urls: list[str] = []
    for m in media_rows:
        url = await _signed(db, m["storage_path"])
        if url:
            media_urls.append(url)
    cover_url = media_urls[0] if media_urls else None
    return ListingDetail.model_validate({**row, "cover_url": cover_url, "media": media_urls})


async def _signed(db: SupabaseHandler, path: str | None) -> str | None:
    if not path:
        return None
    try:
        return await db.storage.signed_url(MEDIA_BUCKET, path)
    except Exception:
        return None
