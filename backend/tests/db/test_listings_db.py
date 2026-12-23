import io

import pytest
from PIL import Image

pytestmark = pytest.mark.db


async def test_draft_is_hidden_until_published(make_user, make_listing, db) -> None:
    host, tenant = await make_user("host"), await make_user("tenant")
    lid = await make_listing(host, publish=False)
    assert (await db.fetchval("select count(*) from v_available_listings")) == 0
    res = await tenant.get("/api/v1/browse/listings")
    assert res.json()["total"] == 0
    await host.post(f"/api/v1/listings/{lid}/state", json={"to": "available"})
    assert (await tenant.get("/api/v1/browse/listings")).json()["total"] == 1


async def test_state_change_keeps_one_state_row_and_two_history_rows(
    make_user, make_listing, db
) -> None:
    host = await make_user("host")
    lid = await make_listing(host)
    await host.post(f"/api/v1/listings/{lid}/state", json={"to": "occupied"})
    states = await db.fetchval(
        "select (select count(*) from available_listings where listing_id=$1)"
        " + (select count(*) from occupied_listings where listing_id=$1)"
        " + (select count(*) from upcoming_listings where listing_id=$1)",
        __import__("uuid").UUID(lid),
    )
    history = await db.fetchval(
        "select count(*) from listing_state_history where listing_id=$1",
        __import__("uuid").UUID(lid),
    )
    assert states == 1 and history == 2


async def test_other_host_cannot_edit(make_user, make_listing) -> None:
    owner, other = await make_user("host"), await make_user("host")
    lid = await make_listing(owner)
    res = await other.patch(f"/api/v1/listings/{lid}", json={"title": "Hijacked"})
    assert res.status_code == 403


async def test_floor_above_total_is_a_friendly_422(make_user, make_listing) -> None:
    host = await make_user("host")
    res = await host.post(
        "/api/v1/listings",
        json={
            "title": "Tall", "monthly_rent": 1000, "type_id": 1, "address_line": "Somewhere",
            "bedrooms": 1, "bathrooms": 1, "floor_number": 9, "total_floors": 3,
        },
    )  # fmt: skip
    assert res.status_code == 422
    assert "total floors" in res.json()["error"]["message"]


async def test_invalid_image_is_rejected_and_valid_one_is_stored(
    make_user, make_listing, db
) -> None:
    host = await make_user("host")
    lid = await make_listing(host)
    bad = await host.post(
        f"/api/v1/listings/{lid}/media", files={"file": ("x.jpg", b"not an image", "image/jpeg")}
    )
    assert bad.status_code == 422
    buf = io.BytesIO()
    Image.new("RGB", (40, 30), "red").save(buf, format="JPEG")
    ok = await host.post(
        f"/api/v1/listings/{lid}/media", files={"file": ("x.jpg", buf.getvalue(), "image/jpeg")}
    )
    assert ok.status_code == 200 and ok.json()["is_cover"] is True


async def test_soft_delete_removes_from_browse(make_user, make_listing) -> None:
    host, tenant = await make_user("host"), await make_user("tenant")
    lid = await make_listing(host)
    assert (await host.delete(f"/api/v1/listings/{lid}")).status_code == 204
    assert (await tenant.get("/api/v1/browse/listings")).json()["total"] == 0


async def test_restrictions_copied_from_host_defaults(make_user, make_listing, db) -> None:
    host = await make_user("host")
    await host.put("/api/v1/me/preferences", json={"host": {"pets_allowed": True}})
    lid = await make_listing(host)
    detail = (await host.get(f"/api/v1/listings/{lid}")).json()
    assert detail["restrictions"]["pets_allowed"] is True
