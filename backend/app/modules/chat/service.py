"""Inquiries and encrypted chat. Observers fan messages out to sockets and notifications."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.core import crypto
from app.core.errors import AppError, Conflict, Forbidden, NotFound, Unprocessable, map_db_error
from app.core.events import (
    CHAT_MESSAGE,
    INQUIRY_CREATED,
    INQUIRY_RESPONDED,
    bus,
    chat_topic,
)
from app.core.notifications import notify
from app.modules.browse.repo import record_event
from app.modules.chat import realtime, repo
from app.modules.chat.schemas import (
    ConversationItem,
    InquiryCreate,
    InquiryCreatedResponse,
    InquiryItem,
    InquiryRespond,
    InquiryRespondResponse,
    MessageCreate,
    MessageItem,
    MessagePage,
    ReadResult,
    TicketResponse,
)
from app.modules.users.repo import is_blocked_either_way
from app.supabase_handler.handler import SupabaseHandler

BLOCKED_STATUSES = {"suspended", "blacklisted", "removed"}
PREVIEW_CHARS = 80


def _encrypt(text: str) -> tuple[bytes, bytes, int]:
    try:
        return crypto.encrypt(text)
    except RuntimeError as exc:
        raise AppError(503, "chat.not_configured", "Chat is not available right now") from exc


def _to_message(row: dict[str, Any], body: str | None = None) -> MessageItem:
    text = (
        body
        if body is not None
        else crypto.decrypt(row["ciphertext"], row["nonce"], row["key_version"])
    )
    return MessageItem(
        message_id=row["message_id"],
        conversation_id=row["conversation_id"],
        sender_id=row["sender_id"],
        body=text,
        sent_at=row["sent_at"],
        read_at=row.get("read_at"),
    )


async def _check_can_contact(db: SupabaseHandler, sender: UUID, recipient: UUID) -> None:
    if await is_blocked_either_way(db, sender, recipient):
        raise Forbidden("chat.blocked", "You cannot message this user")
    if await repo.account_status(db, recipient) in BLOCKED_STATUSES:
        raise Forbidden("chat.recipient_unavailable", "This user is not available")


async def create_inquiry(
    db: SupabaseHandler, tenant_id: UUID, listing_id: UUID, body: InquiryCreate
) -> InquiryCreatedResponse:
    listing = await repo.listing_for_inquiry(db, listing_id)
    if listing is None:
        raise NotFound("listing.not_found", "Listing not found")
    host_id = listing["host_id"]
    if host_id is None:
        raise Unprocessable("inquiry.no_host", "This listing has no host to contact")
    if host_id == tenant_id:
        raise Unprocessable("inquiry.self", "You cannot inquire on your own listing")
    await _check_can_contact(db, tenant_id, host_id)
    if await repo.pending_inquiry_exists(db, tenant_id, listing_id):
        raise Conflict("inquiry.duplicate", "You already have a pending inquiry on this listing")

    cipher = _encrypt(body.message)
    try:
        async with db.tx(tenant_id) as conn:
            inquiry_id = await repo.insert_inquiry(conn, listing_id, tenant_id, body.message)
            conv_id = await repo.upsert_conversation(
                conn, tenant_id, host_id, listing_id, inquiry_id
            )
            message = await repo.insert_message(conn, conv_id, tenant_id, cipher)
    except Exception as exc:
        raise map_db_error(exc) from exc

    await record_event(db, listing_id, tenant_id, "contact")
    await bus.publish(
        INQUIRY_CREATED,
        {
            "inquiry_id": inquiry_id,
            "listing_id": listing_id,
            "listing_title": listing["title"],
            "tenant_id": tenant_id,
            "host_id": host_id,
            "conversation_id": conv_id,
        },
    )
    await _publish_message(conv_id, tenant_id, host_id, _to_message(message, body.message))
    return InquiryCreatedResponse(inquiry_id=inquiry_id, conversation_id=conv_id)


async def list_inquiries(db: SupabaseHandler, user_id: UUID) -> list[InquiryItem]:
    return [InquiryItem.model_validate(r) for r in await repo.list_inquiries(db, user_id)]


async def respond_inquiry(
    db: SupabaseHandler, host_id: UUID, inquiry_id: UUID, body: InquiryRespond
) -> InquiryRespondResponse:
    row = await repo.inquiry_with_host(db, inquiry_id)
    if row is None:
        raise NotFound("inquiry.not_found", "Inquiry not found")
    if row["host_id"] != host_id:
        raise Forbidden("inquiry.forbidden", "Only the listing host can respond")
    await _check_can_contact(db, host_id, row["tenant_id"])
    await repo.set_inquiry_response(db, inquiry_id, body.status, body.host_response)
    if body.host_response and row["conversation_id"]:
        await send_message(
            db, host_id, row["conversation_id"], MessageCreate(body=body.host_response)
        )
    await bus.publish(
        INQUIRY_RESPONDED,
        {**row, "status": body.status, "listing_title": row["listing_title"]},
    )
    return InquiryRespondResponse(inquiry_id=inquiry_id, status=body.status)


async def list_conversations(db: SupabaseHandler, user_id: UUID) -> list[ConversationItem]:
    items = []
    for r in await repo.list_conversations(db, user_id):
        cipher, nonce, version = r.pop("last_cipher"), r.pop("last_nonce"), r.pop("last_version")
        preview = crypto.decrypt(cipher, nonce, version)[:PREVIEW_CHARS] if cipher else None
        items.append(ConversationItem.model_validate({**r, "last_message": preview}))
    return items


async def assert_participant(
    db: SupabaseHandler, user_id: UUID, conversation_id: UUID
) -> dict[str, Any]:
    row = await repo.conversation_row(db, conversation_id)
    if row is None:
        raise NotFound("chat.not_found", "Conversation not found")
    if user_id not in (row["tenant_id"], row["host_id"]):
        raise Forbidden("chat.forbidden", "You are not part of this conversation")
    return row


async def list_messages(
    db: SupabaseHandler, user_id: UUID, conversation_id: UUID, before: int | None, limit: int
) -> MessagePage:
    conv = await assert_participant(db, user_id, conversation_id)
    rows = await repo.message_rows(db, conversation_id, before, limit + 1)
    page = rows[:limit]
    return MessagePage(
        items=[_to_message(r) for r in reversed(page)],
        has_more=len(rows) > limit,
        purged_before=conv["last_purged_at"],
    )


async def send_message(
    db: SupabaseHandler, user_id: UUID, conversation_id: UUID, body: MessageCreate
) -> MessageItem:
    conv = await assert_participant(db, user_id, conversation_id)
    recipient = conv["host_id"] if user_id == conv["tenant_id"] else conv["tenant_id"]
    await _check_can_contact(db, user_id, recipient)
    cipher = _encrypt(body.body)
    try:
        async with db.tx(user_id) as conn:
            row = await repo.insert_message(conn, conversation_id, user_id, cipher)
    except Exception as exc:
        raise map_db_error(exc) from exc
    message = _to_message(row, body.body)
    await _publish_message(conversation_id, user_id, recipient, message)
    return message


async def _publish_message(
    conversation_id: UUID, sender_id: UUID, recipient_id: UUID, message: MessageItem
) -> None:
    payload = {
        "type": "message",
        "conversation_id": conversation_id,
        "sender_id": sender_id,
        "recipient_id": recipient_id,
        "message": message.model_dump(mode="json"),
    }
    await bus.publish(chat_topic(conversation_id), payload)
    await bus.publish(CHAT_MESSAGE, payload)


async def mark_read(db: SupabaseHandler, user_id: UUID, conversation_id: UUID) -> ReadResult:
    await assert_participant(db, user_id, conversation_id)
    marked = await repo.mark_read(db, conversation_id, user_id)
    if marked:
        await bus.publish(
            chat_topic(conversation_id),
            {"type": "read", "conversation_id": conversation_id, "reader_id": user_id},
        )
    return ReadResult(marked=marked)


async def issue_ws_ticket(
    db: SupabaseHandler, user_id: UUID, conversation_id: UUID
) -> TicketResponse:
    await assert_participant(db, user_id, conversation_id)
    return TicketResponse(
        ticket=realtime.issue_ticket(user_id, conversation_id), expires_in=realtime.TICKET_TTL
    )


def register_observers(db: SupabaseHandler) -> None:
    async def on_message(payload: dict[str, Any]) -> None:
        recipient, conv = payload["recipient_id"], payload["conversation_id"]
        if realtime.has_live_socket(conv, recipient):
            return
        if await repo.unread_message_notification_exists(db, recipient, conv):
            return
        await notify(
            db, recipient, "new_message", "New message", payload={"conversation_id": str(conv)}
        )

    async def on_inquiry(payload: dict[str, Any]) -> None:
        await notify(
            db,
            payload["host_id"],
            "inquiry_received",
            "New inquiry",
            payload["listing_title"],
            {"inquiry_id": str(payload["inquiry_id"]), "listing_id": str(payload["listing_id"])},
        )

    async def on_response(payload: dict[str, Any]) -> None:
        await notify(
            db,
            payload["tenant_id"],
            "inquiry_response",
            "Your inquiry got a response",
            payload["listing_title"],
            {"inquiry_id": str(payload["inquiry_id"]), "status": payload["status"]},
        )

    bus.subscribe(CHAT_MESSAGE, on_message)
    bus.subscribe(INQUIRY_CREATED, on_inquiry)
    bus.subscribe(INQUIRY_RESPONDED, on_response)
