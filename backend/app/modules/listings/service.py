"""Host listing management: create/edit/soft-delete, state changes, media, interested tenants."""

from __future__ import annotations

import time
from typing import Any
from uuid import UUID, uuid4

from app.core.config import settings
from app.core.errors import Forbidden, NotFound, Unprocessable, map_db_error
from app.core.events import LISTING_PUBLISHED, LISTING_STATE_CHANGED, bus
from app.modules.listings import repo
from app.modules.listings.media import normalise_image
from app.modules.listings.repo import (
    LISTING_COLS,
    PROPERTY_COLS,
    ListingsRepo,
    PropertiesRepo,
    RestrictionsRepo,
)
from app.modules.listings.schemas import (
    HostListingDetail,
    HostListingItem,
    InterestedTenant,
    ListingCreate,
    ListingUpdate,
    MediaResponse,
    MediaUpdate,
    ReferenceData,
    StateChangeRequest,
    StateChangeResponse,
)
from app.supabase_handler.handler import SupabaseHandler

MEDIA_BUCKET = settings.media_bucket
DHAKA_LAT, DHAKA_LNG = 23.8103, 90.4125
_REF_TTL = 3600.0
_ref_cache: tuple[float, ReferenceData] | None = None


async def get_reference_data(db: SupabaseHandler) -> ReferenceData:
    global _ref_cache
    if _ref_cache and _ref_cache[0] > time.monotonic():
        return _ref_cache[1]
    data = ReferenceData.model_validate(await repo.reference_rows(db))
    _ref_cache = (time.monotonic() + _REF_TTL, data)
    return data


def clear_reference_cache() -> None:
    global _ref_cache
    _ref_cache = None


async def signed_url(db: SupabaseHandler, path: str | None) -> str | None:
    if not path:
        return None
    try:
        return await db.storage.signed_url(MEDIA_BUCKET, path) or None
    except Exception:
        return None


async def list_host_listings(db: SupabaseHandler, host_id: UUID) -> list[HostListingItem]:
    items: list[HostListingItem] = []
    for row in await repo.list_for_host(db, host_id):
        cover = await signed_url(db, row.pop("cover_path", None))
        items.append(HostListingItem.model_validate({**row, "cover_url": cover}))
    return items


async def create_listing(
    db: SupabaseHandler, host_id: UUID, body: ListingCreate
) -> HostListingItem:
    lat = body.latitude if body.latitude is not None else DHAKA_LAT
    lng = body.longitude if body.longitude is not None else DHAKA_LNG
    data = body.model_dump()
    try:
        async with db.tx(host_id) as conn:
            area_id = body.area_id or await repo.assign_area(conn, lat, lng)
            prop = await _insert_property(conn, host_id, data, area_id, lat, lng)
            listing = await ListingsRepo(db).insert(
                {**{k: data[k] for k in LISTING_COLS}, "property_id": prop["property_id"]}, conn
            )
            lid = listing["listing_id"]
            await repo.replace_amenities(conn, prop["property_id"], body.amenity_ids)
            await repo.recompute_landmarks(conn, prop["property_id"])
            if body.restrictions is not None:
                await RestrictionsRepo(db).insert(
                    {"listing_id": lid, **body.restrictions.model_dump()}, conn
                )
            else:
                await repo.copy_host_restrictions(conn, lid, host_id)
    except Exception as exc:
        raise map_db_error(exc) from exc
    return HostListingItem(
        listing_id=lid,
        property_id=prop["property_id"],
        title=body.title,
        monthly_rent=body.monthly_rent,
        state="draft",
        bedrooms=body.bedrooms,
        bathrooms=body.bathrooms,
        freshness_status="active",
        verification_status="unverified",
    )


async def _insert_property(
    conn: Any, host_id: UUID, data: dict[str, Any], area_id: int | None, lat: float, lng: float
) -> dict[str, Any]:
    cols = [c for c in PROPERTY_COLS if c != "area_id"]
    names = ", ".join(["host_id", "area_id", "location", *cols])
    phs = ", ".join(f"${i}" for i in range(4, 4 + len(cols)))
    row = await conn.fetchrow(
        f"insert into properties ({names}) values ($1, $2, "
        f"ST_SetSRID(ST_MakePoint($3, $4), 4326)::geography, {phs}) returning property_id",
        host_id,
        area_id,
        lng,
        *[data[c] for c in cols],
    )
    return dict(row)


async def assert_owner(db: SupabaseHandler, host_id: UUID, listing_id: UUID) -> UUID:
    row = await repo.ownership(db, listing_id)
    if row is None or row["deleted_at"] is not None:
        raise NotFound("listing.not_found", "Listing not found")
    if row["host_id"] != host_id:
        raise Forbidden("listing.forbidden", "You do not own this listing")
    return row["property_id"]


async def get_host_listing(
    db: SupabaseHandler, host_id: UUID, listing_id: UUID
) -> HostListingDetail:
    prop_id = await assert_owner(db, host_id, listing_id)
    row = await repo.get_detail_row(db, listing_id)
    if row is None:
        raise NotFound("listing.not_found", "Listing not found")
    restrictions = await repo.get_restrictions(db, listing_id)
    media_items: list[MediaResponse] = []
    for m in await repo.media_rows(db, prop_id):
        url = await signed_url(db, m["storage_path"])
        if url:
            media_items.append(MediaResponse.model_validate({**m, "url": url}))
    urls = [m.url for m in media_items]
    return HostListingDetail.model_validate(
        {
            **row,
            "restrictions": restrictions,
            "cover_url": urls[0] if urls else None,
            "media": urls,
            "media_items": media_items,
        }
    )


async def update_listing(
    db: SupabaseHandler, host_id: UUID, listing_id: UUID, body: ListingUpdate
) -> HostListingDetail:
    prop_id = await assert_owner(db, host_id, listing_id)
    data = body.model_dump(exclude_unset=True)
    try:
        async with db.tx(host_id) as conn:
            await ListingsRepo(db).update(listing_id, data, conn)
            await PropertiesRepo(db).update(prop_id, data, conn)
            if data.get("amenity_ids") is not None:
                await repo.replace_amenities(conn, prop_id, data["amenity_ids"])
            if "restrictions" in data and data["restrictions"] is not None:
                await RestrictionsRepo(db).update(listing_id, data["restrictions"], conn)
            if "latitude" in data or "longitude" in data:
                await _move_property(conn, prop_id, data)
            await conn.execute(
                "update listings set last_verified_at = now(), freshness_status = 'active' "
                "where listing_id = $1 and freshness_status <> 'expired'",
                listing_id,
            )
    except Exception as exc:
        raise map_db_error(exc) from exc
    return await get_host_listing(db, host_id, listing_id)


async def _move_property(conn: Any, prop_id: UUID, data: dict[str, Any]) -> None:
    cur = await conn.fetchrow(
        "select ST_Y(location::geometry) as lat, ST_X(location::geometry) as lng "
        "from properties where property_id = $1",
        prop_id,
    )
    lat = data.get("latitude") if data.get("latitude") is not None else cur["lat"]
    lng = data.get("longitude") if data.get("longitude") is not None else cur["lng"]
    await repo.insert_location(conn, prop_id, lat, lng)
    if "area_id" not in data:
        area = await repo.assign_area(conn, lat, lng)
        await conn.execute(
            "update properties set area_id = $2 where property_id = $1", prop_id, area
        )
    await repo.recompute_landmarks(conn, prop_id)


async def delete_listing(db: SupabaseHandler, host_id: UUID, listing_id: UUID) -> None:
    await assert_owner(db, host_id, listing_id)
    await db.execute("update listings set deleted_at = now() where listing_id = $1", listing_id)


async def change_listing_state(
    db: SupabaseHandler, host_id: UUID, listing_id: UUID, body: StateChangeRequest
) -> StateChangeResponse:
    await assert_owner(db, host_id, listing_id)
    before = await repo.current_state(db, listing_id)
    if before == body.to and body.to != "upcoming":
        return StateChangeResponse(listing_id=listing_id, state=body.to)
    try:
        async with db.tx(host_id) as conn:
            if before == body.to:  # upcoming -> upcoming: only the date changes
                await conn.execute(
                    "update upcoming_listings set expected_available_date = $2 "
                    "where listing_id = $1",
                    listing_id,
                    body.expected_available_date,
                )
            elif body.to == "available":
                await conn.execute(
                    "insert into available_listings (listing_id) values ($1)", listing_id
                )
            elif body.to == "upcoming":
                if body.expected_available_date is None:
                    raise Unprocessable(
                        "listing.date_required",
                        "Enter the date it becomes available",
                        {"expected_available_date": "required"},
                    )
                await conn.execute(
                    "insert into upcoming_listings (listing_id, expected_available_date) "
                    "values ($1, $2)",
                    listing_id,
                    body.expected_available_date,
                )
            else:
                await conn.execute(
                    "insert into occupied_listings (listing_id) values ($1)", listing_id
                )
            if body.to == "available":
                await conn.execute(
                    "update listings set last_verified_at = now(), freshness_status = 'active' "
                    "where listing_id = $1",
                    listing_id,
                )
    except Exception as exc:
        raise map_db_error(exc) from exc
    payload = {"listing_id": listing_id, "host_id": host_id, "from": before, "to": body.to}
    await bus.publish(LISTING_STATE_CHANGED, payload)
    if body.to == "available" and before in ("draft", "upcoming", "occupied"):
        await bus.publish(LISTING_PUBLISHED, payload)
    return StateChangeResponse(listing_id=listing_id, state=body.to)


async def upload_media(
    db: SupabaseHandler, host_id: UUID, listing_id: UUID, data: bytes, filename: str | None
) -> MediaResponse:
    prop_id = await assert_owner(db, host_id, listing_id)
    existing = await repo.media_rows(db, prop_id)
    if len(existing) >= settings.max_media_per_listing:
        raise Unprocessable(
            "media.too_many", f"A listing can have at most {settings.max_media_per_listing} photos"
        )
    clean, mime, ext = await normalise_image(data, settings.max_media_bytes)
    path = f"{prop_id}/{uuid4()}.{ext}"
    await db.storage.upload(MEDIA_BUCKET, path, clean, mime)
    try:
        async with db.tx(host_id) as conn:
            row = await conn.fetchrow(
                """
                insert into property_media (property_id, storage_path, is_cover, sort_order)
                values ($1, $2, $3, $4)
                returning media_id, storage_path, is_cover, caption, sort_order
                """,
                prop_id,
                path,
                not existing,
                len(existing),
            )
    except Exception as exc:
        await db.storage.delete(MEDIA_BUCKET, path)
        raise map_db_error(exc) from exc
    url = await signed_url(db, path) or ""
    return MediaResponse.model_validate({**dict(row), "url": url})


async def update_media(
    db: SupabaseHandler, host_id: UUID, listing_id: UUID, media_id: UUID, body: MediaUpdate
) -> MediaResponse:
    prop_id = await assert_owner(db, host_id, listing_id)
    row = await repo.media_owner(db, media_id)
    if row is None or row["property_id"] != prop_id:
        raise NotFound("media.not_found", "Photo not found")
    data = body.model_dump(exclude_unset=True)
    try:
        async with db.tx(host_id) as conn:
            if data.get("is_cover") is True:
                await conn.execute(
                    "update property_media set is_cover = false where property_id = $1", prop_id
                )
            for col in ("caption", "is_cover", "sort_order"):
                if col in data and data[col] is not None:
                    await conn.execute(
                        f"update property_media set {col} = $2 where media_id = $1",
                        media_id,
                        data[col],
                    )
    except Exception as exc:
        raise map_db_error(exc) from exc
    fresh = next(m for m in await repo.media_rows(db, prop_id) if m["media_id"] == media_id)
    return MediaResponse.model_validate(
        {**fresh, "url": await signed_url(db, fresh["storage_path"]) or ""}
    )


async def delete_media(
    db: SupabaseHandler, host_id: UUID, listing_id: UUID, media_id: UUID
) -> None:
    prop_id = await assert_owner(db, host_id, listing_id)
    row = await repo.media_owner(db, media_id)
    if row is None or row["property_id"] != prop_id:
        raise NotFound("media.not_found", "Photo not found")
    async with db.tx(host_id) as conn:
        await conn.execute("delete from property_media where media_id = $1", media_id)
        if row["is_cover"]:
            await conn.execute(
                "update property_media set is_cover = true where media_id = ("
                "select media_id from property_media where property_id = $1 "
                "order by sort_order, uploaded_at limit 1)",
                prop_id,
            )
    try:
        await db.storage.delete(MEDIA_BUCKET, row["storage_path"])
    except Exception:
        pass  # orphaned object is harmless; the row is already gone


async def list_interested(
    db: SupabaseHandler, host_id: UUID, listing_id: UUID
) -> list[InterestedTenant]:
    await assert_owner(db, host_id, listing_id)
    rows = await repo.interested_tenants(db, listing_id, host_id)
    return [InterestedTenant.model_validate(r) for r in rows]
