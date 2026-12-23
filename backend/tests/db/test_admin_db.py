import io

import pytest
from PIL import Image

from app.modules.admin import automod

pytestmark = pytest.mark.db


def jpeg() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (60, 40), "blue").save(buf, format="JPEG")
    return buf.getvalue()


async def test_non_admin_is_forbidden(make_user) -> None:
    tenant = await make_user("tenant")
    assert (await tenant.get("/api/v1/admin/overview")).status_code == 403


async def test_admin_overview_and_users(make_user) -> None:
    admin = await make_user("admin")
    assert (await admin.get("/api/v1/admin/overview")).status_code == 200
    assert (await admin.get("/api/v1/admin/users")).json()["total"] >= 1


async def test_suspension_sets_status_audits_and_blocks_account(make_user, db) -> None:
    admin, tenant = await make_user("admin"), await make_user("tenant")
    res = await admin.post(
        "/api/v1/admin/moderation-actions",
        json={"action_type": "suspension", "target_user_id": str(tenant.id), "reason": "abuse"},
    )
    assert res.status_code == 200, res.text
    assert (
        await db.fetchval("select account_status::text from users where id=$1", tenant.id)
        == "suspended"
    )
    assert await db.fetchval("select count(*) from audit_log") >= 1
    blocked = await tenant.get("/api/v1/me/dashboard")
    assert blocked.status_code == 403 and blocked.json()["error"]["code"] == "account_blocked"
    restore = await admin.post(
        "/api/v1/admin/moderation-actions",
        json={
            "action_type": "restoration",
            "target_user_id": str(tenant.id),
            "reason": "appeal ok",
        },
    )
    assert restore.status_code == 200


async def test_nid_document_deleted_after_decision(make_user, db) -> None:
    admin, host = await make_user("admin"), await make_user("host")
    sub = await host.post(
        "/api/v1/me/verification", files={"file": ("nid.jpg", jpeg(), "image/jpeg")}
    )
    assert sub.status_code == 200, sub.text
    rid = sub.json()["request_id"]
    assert len(db.storage.objects) == 1
    doc = await admin.get(f"/api/v1/admin/verification-requests/{rid}/document")
    assert doc.status_code == 200 and doc.json()["url"].startswith("https://")
    done = await admin.post(
        f"/api/v1/admin/verification-requests/{rid}/decision", json={"approve": True}
    )
    assert done.status_code == 200
    assert db.storage.objects == {}
    assert (
        await db.fetchval("select verification_status::text from hosts where user_id=$1", host.id)
        == "verified"
    )


async def test_report_workflow(make_user, make_listing) -> None:
    admin, host, tenant = (
        await make_user("admin"),
        await make_user("host"),
        await make_user("tenant"),
    )
    lid = await make_listing(host)
    rep = await tenant.post(
        "/api/v1/reports", json={"target_listing_id": lid, "report_type": "fake_listing"}
    )
    rid = rep.json()["report_id"]
    upd = await admin.patch(
        f"/api/v1/admin/reports/{rid}", json={"assign_to_me": True, "status": "under_review"}
    )
    assert upd.status_code == 200 and upd.json()["status"] == "under_review"


async def test_auto_moderation_warns_but_never_removes(make_user, make_listing, db) -> None:
    await make_user("admin")
    host = await make_user("host")
    raters = [await make_user("tenant") for _ in range(5)]
    for r in raters:  # seed low ratings directly; the evidence path is covered elsewhere
        await db.execute(
            "insert into ratings (rater_id, ratee_id, overall_score, interaction_level, weight) "
            "values ($1, $2, 1, 'verified_tenancy', 1)",
            r.id, host.id,
        )  # fmt: skip
    counts = await automod.auto_moderate(db)
    assert counts["warned"] == 1
    status = await db.fetchval("select account_status::text from users where id=$1", host.id)
    assert status == "warned"
    assert await db.fetchval("select count(*) from users where id=$1", host.id) == 1
