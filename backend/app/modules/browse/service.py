"""Available listings for the browse page. Filters land in I4."""

from app.modules.browse.schemas import ListingCard, ListingPage
from app.supabase_handler.handler import SupabaseHandler

_COLUMNS = (
    "listing_id, title, monthly_rent, property_type, bedrooms, bathrooms, area_name, host_rating"
)


async def list_listings(db: SupabaseHandler, page: int, page_size: int) -> ListingPage:
    offset = (page - 1) * page_size
    total_row = await db.fetchrow("select count(*)::int as total from v_available_listings")
    total = int(total_row["total"]) if total_row else 0
    rows = await db.fetch(
        f"""
        select {_COLUMNS}
        from v_available_listings
        order by available_since desc nulls last, listing_id
        limit $1 offset $2
        """,
        page_size,
        offset,
    )
    return ListingPage(
        items=[ListingCard.model_validate(row) for row in rows],
        total=total,
        page=page,
        page_size=page_size,
    )
