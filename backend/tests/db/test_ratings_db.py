import pytest

pytestmark = pytest.mark.db


async def tenancy(host, tenant, lid):
    bid = (await tenant.post(f"/api/v1/listings/{lid}/bookings", json={})).json()["booking_id"]
    await host.patch(f"/api/v1/bookings/{bid}", json={"action": "confirm"})
    await host.post(f"/api/v1/bookings/{bid}/handover", json={})


async def test_rating_without_evidence_is_forbidden(make_user) -> None:
    host, tenant = await make_user("host"), await make_user("tenant")
    res = await tenant.post("/api/v1/ratings", json={"ratee_id": str(host.id), "overall_score": 5})
    assert res.status_code == 403


async def test_rating_after_tenancy_weighted_and_duplicate_conflicts(
    make_user, make_listing, db
) -> None:
    host, tenant = await make_user("host"), await make_user("tenant")
    lid = await make_listing(host)
    await tenancy(host, tenant, lid)
    body = {"ratee_id": str(host.id), "listing_id": lid, "overall_score": 4, "scores": {}}
    res = await tenant.post("/api/v1/ratings", json=body)
    assert res.status_code == 200, res.text
    assert res.json()["interaction_level"] == "verified_tenancy" and res.json()["weight"] > 0
    assert (
        await db.fetchval("select rating_count from user_reputation where user_id=$1", host.id) == 1
    )
    dup = await tenant.post("/api/v1/ratings", json=body)
    assert dup.status_code == 409 and dup.json()["error"]["code"] == "rating.duplicate"


async def test_self_rating_rejected(make_user) -> None:
    host = await make_user("host")
    res = await host.post("/api/v1/ratings", json={"ratee_id": str(host.id), "overall_score": 5})
    assert res.status_code in (403, 422)


async def test_report_requires_exactly_one_target(make_user, make_listing) -> None:
    host, tenant = await make_user("host"), await make_user("tenant")
    lid = await make_listing(host)
    ok = await tenant.post(
        "/api/v1/reports", json={"target_listing_id": lid, "report_type": "fake_listing"}
    )
    assert ok.status_code == 200 and ok.json()["status"] == "open"
    bad = await tenant.post(
        "/api/v1/reports",
        json={
            "target_listing_id": lid,
            "target_user_id": str(host.id),
            "report_type": "fake_listing",
        },
    )
    assert bad.status_code == 422
