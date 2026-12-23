from uuid import UUID

import pytest

pytestmark = pytest.mark.db


async def inquire(tenant, lid, text="Is it available?"):
    res = await tenant.post(f"/api/v1/listings/{lid}/inquiries", json={"message": text})
    assert res.status_code == 200, res.text
    return res.json()["conversation_id"]


async def test_messages_are_encrypted_at_rest_and_readable(make_user, make_listing, db) -> None:
    host, tenant = await make_user("host"), await make_user("tenant")
    lid = await make_listing(host, restrictions={})
    conv = await inquire(tenant, lid, "Secret hello")
    row = await db.fetchrow("select ciphertext, nonce, key_version from chat_messages")
    assert b"Secret hello" not in bytes(row["ciphertext"]) and row["key_version"] == 1
    page = (await host.get(f"/api/v1/conversations/{conv}/messages")).json()
    assert [m["body"] for m in page["items"]] == ["Secret hello"]
    # the DB counter is maintained by the trigger only (not double counted)
    assert await db.fetchval("select message_count from chat_conversations") == 1


async def test_key_rotation_keeps_old_messages_readable(
    make_user, make_listing, monkeypatch
) -> None:
    import base64
    import json

    from app.core.config import settings

    host, tenant = await make_user("host"), await make_user("tenant")
    conv = await inquire(tenant, await make_listing(host), "from v1")
    keys = {"1": base64.b64encode(b"k" * 32).decode(), "2": base64.b64encode(b"z" * 32).decode()}
    monkeypatch.setattr(settings, "chat_keys", json.dumps(keys))
    monkeypatch.setattr(settings, "chat_active_key_version", 2)
    await host.post(f"/api/v1/conversations/{conv}/messages", json={"body": "from v2"})
    bodies = [
        m["body"]
        for m in (await tenant.get(f"/api/v1/conversations/{conv}/messages")).json()["items"]
    ]
    assert bodies == ["from v1", "from v2"]


async def test_non_participant_is_forbidden(make_user, make_listing) -> None:
    host, tenant, other = (
        await make_user("host"),
        await make_user("tenant"),
        await make_user("tenant"),
    )
    conv = await inquire(tenant, await make_listing(host))
    assert (await other.get(f"/api/v1/conversations/{conv}/messages")).status_code == 403
    assert (
        await other.post("/api/v1/ws/ticket", json={"conversation_id": conv})
    ).status_code == 403


async def test_blocked_user_cannot_send(make_user, make_listing) -> None:
    host, tenant = await make_user("host"), await make_user("tenant")
    conv = await inquire(tenant, await make_listing(host))
    await host.post("/api/v1/me/blocks", json={"user_id": str(tenant.id)})
    res = await tenant.post(f"/api/v1/conversations/{conv}/messages", json={"body": "hi"})
    assert res.status_code == 403 and res.json()["error"]["code"] == "chat.blocked"


async def test_purge_keeps_message_count(make_user, make_listing, db) -> None:
    host, tenant = await make_user("host"), await make_user("tenant")
    conv = await inquire(tenant, await make_listing(host))
    await db.execute("update chat_messages set expires_at = now() - interval '1 day'")
    await db.execute("select purge_expired_chat_messages()")
    page = (await tenant.get(f"/api/v1/conversations/{conv}/messages")).json()
    assert page["items"] == [] and page["purged_before"] is not None
    assert (
        await db.fetchval(
            "select message_count from chat_conversations where conversation_id=$1", UUID(conv)
        )
        == 1
    )


async def test_inquiry_notifies_host_and_response_notifies_tenant(make_user, make_listing) -> None:
    host, tenant = await make_user("host"), await make_user("tenant")
    lid = await make_listing(host)
    await inquire(tenant, lid)
    inbox = (await host.get("/api/v1/me/notifications")).json()
    assert any(n["type"] == "inquiry_received" for n in inbox["items"])
    inquiry_id = (await host.get("/api/v1/me/inquiries")).json()[0]["inquiry_id"]
    res = await host.post(
        f"/api/v1/inquiries/{inquiry_id}/respond",
        json={"status": "responded", "host_response": "Yes"},
    )
    assert res.status_code == 200
    assert any(
        n["type"] == "inquiry_response"
        for n in (await tenant.get("/api/v1/me/notifications")).json()["items"]
    )


async def test_duplicate_pending_inquiry_conflicts(make_user, make_listing) -> None:
    host, tenant = await make_user("host"), await make_user("tenant")
    lid = await make_listing(host)
    await inquire(tenant, lid)
    res = await tenant.post(f"/api/v1/listings/{lid}/inquiries", json={"message": "again"})
    assert res.status_code == 409
