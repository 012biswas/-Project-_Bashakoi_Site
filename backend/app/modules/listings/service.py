"""Host listing creation, state changes, and media upload."""

from __future__ import annotations

from datetime import date
from uuid import UUID, uuid4

from app.core.errors import Forbidden, NotFound, Unprocessable, map_db_error
from app.modules.listings.schemas import (
    AreaRef,
    HostListingDetail,
    HostListingItem,
    ListingCreate,
    ListingUpdate,
    MediaResponse,
    PropertyTypeRef,
    ReferenceData,
    StateChangeRequest,
)
from app.supabase_handler.handler import SupabaseHandler

MEDIA_BUCKET = "listing-media"
MAX_MEDIA_BYTES = 5 * 1024 * 1024
ALLOWED_MIME = {"image/jpeg", "image/png", "image/webp"}
DHAKA_LAT = 23.8103
DHAKA_LNG = 90.4125


async def get_reference_data(db: SupabaseHandler) -> ReferenceData:
    areas = await db.fetch("select area_id, name from areas order by name")
    types = await db.fetch("select type_id, code, name from property_types order by type_id")
    return ReferenceData(
        areas=[AreaRef.model_validate(a) for a in areas],
        property_types=[PropertyTypeRef.model_validate(t) for t in types],
    )


async def list_host_listings(db: SupabaseHandler, host_id: UUID) -> list[HostListingItem]:
    rows = await db.fetch(
        """
        select l.listing_id, l.property_id, l.title, l.monthly_rent,
               a.name as area_name, pt.code as property_type,
               p.bedrooms, p.bathrooms,
               case
                 when al.listing_id is not null then 'available'
                 when ul.listing_id is not null then 'upcoming'
                 when ol.listing_id is not null then 'occupied'
                 else 'draft'
               end as state,
               (
                 select pm.storage_path from property_media pm
                 where pm.property_id = p.property_id
                 order by pm.is_cover desc, pm.sort_order asc, pm.uploaded_at asc
                 limit 1
               ) as cover_path
        from listings l
        join properties p on p.property_id = l.property_id
        join property_types pt on pt.type_id = p.type_id
        left join areas a on a.area_id = p.area_id
        left join available_listings al on al.listing_id = l.listing_id
        left join upcoming_listings ul on ul.listing_id = l.listing_id
        left join occupied_listings ol on ol.listing_id = l.listing_id
        where p.host_id = $1 and l.deleted_at is null
        order by l.created_at desc
        """,
        host_id,
    )
    items: list[HostListingItem] = []
    for row in rows:
        cover_url = await _try_signed_url(db, row.pop("cover_path", None))
        items.append(HostListingItem.model_validate({**row, "cover_url": cover_url}))
    return items


async def create_listing(
    db: SupabaseHandler, host_id: UUID, body: ListingCreate
) -> HostListingItem:
    lat = body.latitude if body.latitude is not None else DHAKA_LAT
    lng = body.longitude if body.longitude is not None else DHAKA_LNG
    try:
        async with db.tx(host_id) as conn:
            prop_id = await conn.fetchval(
                """
                insert into properties (
                    host_id, type_id, area_id, address_line, location,
                    size_sqft, bedrooms, bathrooms
                )
                values (
                    $1, $2, $3, $4,
                    ST_SetSRID(ST_MakePoint($5, $6), 4326)::geography,
                    $7, $8, $9
                )
                returning property_id
                """,
                host_id,
                body.type_id,
                body.area_id,
                body.address_line,
                lng,
                lat,
                body.size_sqft,
                body.bedrooms,
                body.bathrooms,
            )
            listing_id = await conn.fetchval(
                """
                insert into listings (property_id, title, description, monthly_rent)
                values ($1, $2, $3, $4)
                returning listing_id
                """,
                prop_id,
                body.title,
                body.description,
                body.monthly_rent,
            )
            await conn.execute(
                "insert into listing_restrictions (listing_id) values ($1)",
                listing_id,
            )
    except Exception as exc:
        raise map_db_error(exc) from exc

    return HostListingItem(
        listing_id=listing_id,
        property_id=prop_id,
        title=body.title,
        monthly_rent=body.monthly_rent,
        state="draft",
        bedrooms=body.bedrooms,
        bathrooms=body.bathrooms,
    )


async def get_host_listing(
    db: SupabaseHandler, host_id: UUID, listing_id: UUID
) -> HostListingDetail:
    await _assert_owner(db, host_id, listing_id)
    row = await db.fetchrow(
        """
        select l.listing_id, l.property_id, l.title, l.description, l.monthly_rent,
               p.type_id, p.area_id, p.address_line, p.size_sqft, p.bedrooms, p.bathrooms,
               a.name as area_name, pt.code as property_type,
               case
                 when al.listing_id is not null then 'available'
                 when ul.listing_id is not null then 'upcoming'
                 when ol.listing_id is not null then 'occupied'
                 else 'draft'
               end as state
        from listings l
        join properties p on p.property_id = l.property_id
        join property_types pt on pt.type_id = p.type_id
        left join areas a on a.area_id = p.area_id
        left join available_listings al on al.listing_id = l.listing_id
        left join upcoming_listings ul on ul.listing_id = l.listing_id
        left join occupied_listings ol on ol.listing_id = l.listing_id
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
        row["property_id"],
    )
    media: list[str] = []
    for m in media_rows:
        url = await _try_signed_url(db, m["storage_path"])
        if url:
            media.append(url)
    return HostListingDetail.model_validate(
        {**row, "cover_url": media[0] if media else None, "media": media}
    )


async def update_listing(
    db: SupabaseHandler, host_id: UUID, listing_id: UUID, body: ListingUpdate
) -> HostListingDetail:
    prop_id = await _assert_owner(db, host_id, listing_id)
    data = body.model_dump(exclude_unset=True)
    listing_cols = {k: data[k] for k in ("title", "description", "monthly_rent") if k in data}
    prop_cols = {
        k: data[k]
        for k in ("type_id", "area_id", "address_line", "bedrooms", "bathrooms", "size_sqft")
        if k in data
    }
    try:
        async with db.tx(host_id) as conn:
            if listing_cols:
                sets = ", ".join(f"{c} = ${i + 2}" for i, c in enumerate(listing_cols))
                await conn.execute(
                    f"update listings set {sets} where listing_id = $1",
                    listing_id,
                    *listing_cols.values(),
                )
            if prop_cols:
                sets = ", ".join(f"{c} = ${i + 2}" for i, c in enumerate(prop_cols))
                await conn.execute(
                    f"update properties set {sets} where property_id = $1",
                    prop_id,
                    *prop_cols.values(),
                )
    except Exception as exc:
        raise map_db_error(exc) from exc
    return await get_host_listing(db, host_id, listing_id)


async def change_listing_state(
    db: SupabaseHandler, host_id: UUID, listing_id: UUID, body: StateChangeRequest
) -> dict[str, str]:
    await _assert_owner(db, host_id, listing_id)
    try:
        async with db.tx(host_id) as conn:
            if body.to == "available":
                await conn.execute(
                    """
                    insert into available_listings (listing_id)
                    values ($1) on conflict do nothing
                    """,
                    listing_id,
                )
            elif body.to == "upcoming":
                exp = body.expected_available_date or date.today()
                await conn.execute(
                    """
                    insert into upcoming_listings (listing_id, expected_available_date)
                    values ($1, $2)
                    on conflict (listing_id) do update
                      set expected_available_date = excluded.expected_available_date
                    """,
                    listing_id,
                    exp,
                )
            else:
                await conn.execute(
                    "insert into occupied_listings (listing_id) values ($1) on conflict do nothing",
                    listing_id,
                )
    except Exception as exc:
        raise map_db_error(exc) from exc
    return {"listing_id": str(listing_id), "state": body.to}


async def upload_media(
    db: SupabaseHandler,
    host_id: UUID,
    listing_id: UUID,
    data: bytes,
    mime: str,
    filename: str | None,
) -> MediaResponse:
    prop_id = await _assert_owner(db, host_id, listing_id)
    if mime not in ALLOWED_MIME:
        raise Unprocessable("media.invalid_type", "Only JPEG, PNG, or WebP images are allowed")
    if not data or len(data) > MAX_MEDIA_BYTES:
        raise Unprocessable("media.invalid_size", "Image must be under 5 MB")

    ext = (filename or "photo.jpg").rsplit(".", 1)[-1].lower()[:5]
    storage_path = f"{prop_id}/{uuid4()}.{ext}"
    await db.storage.upload(MEDIA_BUCKET, storage_path, data, mime)

    existing = await db.fetchrow(
        "select 1 from property_media where property_id = $1 limit 1", prop_id
    )
    is_cover = existing is None
    row = await db.fetchrow(
        """
        insert into property_media (property_id, storage_path, is_cover)
        values ($1, $2, $3)
        returning media_id, storage_path, is_cover
        """,
        prop_id,
        storage_path,
        is_cover,
    )
    if row is None:
        raise Unprocessable("media.save_failed", "Could not save media record")
    url = await _try_signed_url(db, storage_path) or ""
    return MediaResponse(
        media_id=row["media_id"],
        storage_path=row["storage_path"],
        url=url,
        is_cover=row["is_cover"],
    )


async def _assert_owner(db: SupabaseHandler, host_id: UUID, listing_id: UUID) -> UUID:
    row = await db.fetchrow(
        """
        select p.property_id, p.host_id
        from listings l
        join properties p on p.property_id = l.property_id
        where l.listing_id = $1 and l.deleted_at is null
        """,
        listing_id,
    )
    if row is None:
        raise NotFound("listing.not_found", "Listing not found")
    if row["host_id"] != host_id:
        raise Forbidden("listing.forbidden", "You do not own this listing")
    return row["property_id"]


async def _try_signed_url(db: SupabaseHandler, path: str | None) -> str | None:
    if not path:
        return None
    try:
        return await db.storage.signed_url(MEDIA_BUCKET, path)
    except Exception:
        return None
