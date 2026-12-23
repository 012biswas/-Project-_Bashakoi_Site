import pytest

pytestmark = pytest.mark.db


async def booked(host, tenant, lid, confirm=True):
    res = await tenant.post(f"/api/v1/listings/{lid}/bookings", json={})
    assert res.status_code == 200, res.text
    bid = res.json()["booking_id"]
    if confirm:
        ok = await host.patch(f"/api/v1/bookings/{bid}", json={"action": "confirm"})
        assert ok.status_code == 200, ok.text
    return bid


async def test_second_active_booking_conflicts(make_user, make_listing) -> None:
    host, t1, t2 = await make_user("host"), await make_user("tenant"), await make_user("tenant")
    lid = await make_listing(host)
    await booked(host, t1, lid, confirm=False)
    res = await t2.post(f"/api/v1/listings/{lid}/bookings", json={})
    assert res.status_code == 409


async def test_handover_creates_tenancy_and_marks_occupied(make_user, make_listing, db) -> None:
    host, tenant = await make_user("host"), await make_user("tenant")
    lid = await make_listing(host)
    bid = await booked(host, tenant, lid)
    res = await host.post(f"/api/v1/bookings/{bid}/handover", json={})
    assert res.status_code == 200, res.text
    assert await db.fetchval("select count(*) from occupied_listings") == 1
    assert (await tenant.get("/api/v1/me/tenancies")).json()[0]["listing_id"] == lid
    ended = await host.post(f"/api/v1/tenancies/{res.json()['tenancy_id']}/end")
    assert ended.status_code == 200


async def test_only_the_host_confirms_and_tenant_cancels(make_user, make_listing) -> None:
    host, tenant, other = (
        await make_user("host"),
        await make_user("tenant"),
        await make_user("host"),
    )
    lid = await make_listing(host)
    bid = await booked(host, tenant, lid, confirm=False)
    assert (
        await other.patch(f"/api/v1/bookings/{bid}", json={"action": "confirm"})
    ).status_code == 403
    assert (
        await tenant.patch(f"/api/v1/bookings/{bid}", json={"action": "cancel"})
    ).status_code == 200


async def test_host_cannot_create_booking(make_user, make_listing) -> None:
    host = await make_user("host")
    lid = await make_listing(host)
    assert (await host.post(f"/api/v1/listings/{lid}/bookings", json={})).status_code == 403
