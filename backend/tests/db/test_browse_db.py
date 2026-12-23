import pytest

pytestmark = pytest.mark.db


async def search(api, **params):
    res = await api.get("/api/v1/browse/listings", params=params)
    assert res.status_code == 200, res.text
    return res.json()


async def test_individual_filters(make_user, make_listing) -> None:
    host, tenant = await make_user("host"), await make_user("tenant")
    await make_listing(host, title="Cheap room", monthly_rent=8000, bedrooms=1, type_id=3)
    await make_listing(host, title="Big flat", monthly_rent=40000, bedrooms=4, size_sqft=1800)
    assert (await search(tenant))["total"] == 2
    assert (await search(tenant, rent_max=10000))["total"] == 1
    assert (await search(tenant, rent_min=20000))["total"] == 1
    assert (await search(tenant, bedrooms_min=3))["total"] == 1
    assert (await search(tenant, q="room"))["total"] == 1
    assert (await search(tenant, type_codes="room"))["total"] == 1
    assert (await search(tenant, size_min=1500))["total"] == 1


async def test_near_filter_and_combined(make_user, make_listing) -> None:
    host, tenant = await make_user("host"), await make_user("tenant")
    await make_listing(host, monthly_rent=25000)  # Mirpur 10 area
    await make_listing(host, monthly_rent=25000, latitude=23.7461, longitude=90.3742)  # Dhanmondi
    near = await search(
        tenant, near_lat=23.8223, near_lng=90.3654, radius_m=2000, bedrooms_min=2, rent_max=30000
    )
    assert near["total"] == 1


async def test_compatible_only_hides_pets_disallowed(make_user, make_listing) -> None:
    host = await make_user("host")
    tenant = await make_user("tenant", has_pets=True)
    await make_listing(host)  # default restrictions: pets_allowed = false
    assert (await search(tenant))["total"] == 0
    assert (await search(tenant, compatible_only="false"))["total"] == 1


async def test_blocked_host_listing_never_appears(make_user, make_listing) -> None:
    host, tenant = await make_user("host"), await make_user("tenant")
    await make_listing(host)
    await tenant.post("/api/v1/me/blocks", json={"user_id": str(host.id)})
    assert (await search(tenant))["total"] == 0
    assert (await search(host))["total"] == 0  # symmetric


async def test_ids_returns_exact_set(make_user, make_listing) -> None:
    host, tenant = await make_user("host"), await make_user("tenant")
    a = await make_listing(host)
    await make_listing(host)
    res = await search(tenant, ids=a)
    assert [i["listing_id"] for i in res["items"]] == [a]


async def test_map_markers_match_browse_ids(make_user, make_listing) -> None:
    host, tenant = await make_user("host"), await make_user("tenant")
    await make_listing(host)
    await make_listing(host, monthly_rent=50000)
    browse = {i["listing_id"] for i in (await search(tenant, rent_max=30000))["items"]}
    markers = (await tenant.get("/api/v1/map/markers", params={"rent_max": 30000})).json()
    assert {m["listing_id"] for m in markers["markers"]} == browse and not markers["truncated"]


async def test_saved_search_notifies_on_publish(make_user, make_listing) -> None:
    host, tenant = await make_user("host"), await make_user("tenant")
    made = await tenant.post(
        "/api/v1/me/saved-searches", json={"name": "Cheap", "filters": {"rent_max": 30000}}
    )
    assert made.status_code == 200
    await make_listing(host, monthly_rent=20000)
    notes = (await tenant.get("/api/v1/me/notifications")).json()
    assert [n["type"] for n in notes["items"]] == ["saved_search_match"]


async def test_favorites_roundtrip(make_user, make_listing) -> None:
    host, tenant = await make_user("host"), await make_user("tenant")
    lid = await make_listing(host)
    assert (await tenant.put(f"/api/v1/me/favorites/{lid}")).status_code == 204
    favs = (await tenant.get("/api/v1/me/favorites")).json()
    assert favs["total"] == 1 and favs["items"][0]["is_favorite"] is True
    assert (await tenant.delete(f"/api/v1/me/favorites/{lid}")).status_code == 204
    assert (await tenant.get("/api/v1/me/favorites")).json()["total"] == 0


async def test_short_dwell_is_recorded_as_bounce(make_user, make_listing, db) -> None:
    host, tenant = await make_user("host"), await make_user("tenant")
    lid = await make_listing(host)
    await tenant.post(
        f"/api/v1/browse/listings/{lid}/events", json={"type": "dwell", "dwell_seconds": 2}
    )
    assert await db.fetchval("select count(*) from listing_events where event_type = 'bounce'") == 1
