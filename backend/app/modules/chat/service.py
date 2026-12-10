"""Inquiries and polling-based chat (plaintext marker until AES-GCM)."""

from __future__ import annotations

from uuid import UUID

from app.core.errors import Forbidden, NotFound, Unprocessable, map_db_error
from app.modules.chat.schemas import (
    ConversationItem,
    InquiryCreate,
    InquiryCreatedResponse,
    InquiryItem,
    InquiryRespond,
    MessageCreate,
    MessageItem,
)
from app.supabase_handler.handler import SupabaseHandler


async def create_inquiry(
    db: SupabaseHandler, tenant_id: UUID, listing_id: UUID, body: InquiryCreate
) -> InquiryCreatedResponse:
    listing = await db.fetchrow(
        """
        select l.listing_id, p.host_id
        from listings l
        join properties p on p.property_id = l.property_id
        where l.listing_id = $1 and l.deleted_at is null
        """,
        listing_id,
    )
    if listing is None:
        raise NotFound("listing.not_found", "Listing not found")
    host_id = listing["host_id"]
    if host_id is None:
        raise Unprocessable("inquiry.no_host", "This listing has no host to contact")
    if host_id == tenant_id:
        raise Unprocessable("inquiry.self", "You cannot inquire on your own listing")

    try:
        async with db.tx(tenant_id) as conn:
            inquiry_id = await conn.fetchval(
                """
                insert into inquiries (listing_id, tenant_id, message)
                values ($1, $2, $3)
                returning inquiry_id
                """,
                listing_id,
                tenant_id,
                body.message,
            )
            conv_id = await conn.fetchval(
                """
                insert into chat_conversations (
                    tenant_id, host_id, listing_id, inquiry_id, initiated_by
                )
                values ($1, $2, $3, $4, $1)
                on conflict (tenant_id, host_id, listing_id)
                do update set inquiry_id = excluded.inquiry_id
                returning conversation_id
                """,
                tenant_id,
                host_id,
                listing_id,
                inquiry_id,
            )
            await conn.execute(
                """
                insert into chat_messages
                    (conversation_id, sender_id, ciphertext, nonce, key_version)
                values ($1, $2, $3, $4, 0)
                """,
                conv_id,
                tenant_id,
                body.message.encode("utf-8"),
                b"",
            )
            await conn.execute(
                """
                update chat_conversations
                set message_count = message_count + 1,
                    first_message_at = coalesce(first_message_at, now()),
                    last_message_at = now()
                where conversation_id = $1
                """,
                conv_id,
            )
    except Exception as exc:
        raise map_db_error(exc) from exc

    return InquiryCreatedResponse(inquiry_id=inquiry_id, conversation_id=conv_id)


async def list_inquiries(db: SupabaseHandler, user_id: UUID) -> list[InquiryItem]:
    rows = await db.fetch(
        """
        select i.inquiry_id, i.listing_id, l.title as listing_title,
               i.tenant_id, coalesce(tu.display_name, tu.full_name) as tenant_name,
               p.host_id, coalesce(hu.display_name, hu.full_name) as host_name,
               i.message, i.status, i.host_response, i.created_at,
               c.conversation_id
        from inquiries i
        join listings l on l.listing_id = i.listing_id
        join properties p on p.property_id = l.property_id
        join users tu on tu.id = i.tenant_id
        join users hu on hu.id = p.host_id
        left join chat_conversations c
          on c.tenant_id = i.tenant_id and c.host_id = p.host_id and c.listing_id = i.listing_id
        where i.tenant_id = $1 or p.host_id = $1
        order by i.created_at desc
        """,
        user_id,
    )
    return [InquiryItem.model_validate(r) for r in rows]


async def respond_inquiry(
    db: SupabaseHandler, host_id: UUID, inquiry_id: UUID, body: InquiryRespond
) -> dict[str, str]:
    row = await db.fetchrow(
        """
        select i.inquiry_id, p.host_id
        from inquiries i
        join listings l on l.listing_id = i.listing_id
        join properties p on p.property_id = l.property_id
        where i.inquiry_id = $1
        """,
        inquiry_id,
    )
    if row is None:
        raise NotFound("inquiry.not_found", "Inquiry not found")
    if row["host_id"] != host_id:
        raise Forbidden("inquiry.forbidden", "Only the listing host can respond")

    await db.execute(
        """
        update inquiries
        set status = $2::inquiry_status, host_response = $3, responded_at = now()
        where inquiry_id = $1
        """,
        inquiry_id,
        body.status,
        body.host_response,
    )
    return {"inquiry_id": str(inquiry_id), "status": body.status}


async def list_conversations(db: SupabaseHandler, user_id: UUID) -> list[ConversationItem]:
    rows = await db.fetch(
        """
        select c.conversation_id, c.listing_id, l.title as listing_title,
               case when c.tenant_id = $1 then c.host_id else c.tenant_id end as counterparty_id,
               case when c.tenant_id = $1
                    then coalesce(hu.display_name, hu.full_name)
                    else coalesce(tu.display_name, tu.full_name)
               end as counterparty_name,
               c.message_count, c.last_message_at
        from chat_conversations c
        left join listings l on l.listing_id = c.listing_id
        join users tu on tu.id = c.tenant_id
        join users hu on hu.id = c.host_id
        where c.tenant_id = $1 or c.host_id = $1
        order by coalesce(c.last_message_at, c.created_at) desc
        """,
        user_id,
    )
    return [ConversationItem.model_validate(r) for r in rows]


async def list_messages(
    db: SupabaseHandler, user_id: UUID, conversation_id: UUID
) -> list[MessageItem]:
    await _assert_participant(db, user_id, conversation_id)
    rows = await db.fetch(
        """
        select message_id, conversation_id, sender_id, ciphertext, sent_at
        from chat_messages
        where conversation_id = $1
        order by sent_at asc, message_id asc
        """,
        conversation_id,
    )
    return [
        MessageItem(
            message_id=r["message_id"],
            conversation_id=r["conversation_id"],
            sender_id=r["sender_id"],
            body=bytes(r["ciphertext"]).decode("utf-8", errors="replace"),
            sent_at=r["sent_at"],
        )
        for r in rows
    ]


async def send_message(
    db: SupabaseHandler, user_id: UUID, conversation_id: UUID, body: MessageCreate
) -> MessageItem:
    await _assert_participant(db, user_id, conversation_id)
    async with db.tx(user_id) as conn:
        row = await conn.fetchrow(
            """
            insert into chat_messages (conversation_id, sender_id, ciphertext, nonce, key_version)
            values ($1, $2, $3, $4, 0)
            returning message_id, conversation_id, sender_id, sent_at
            """,
            conversation_id,
            user_id,
            body.body.encode("utf-8"),
            b"",
        )
        await conn.execute(
            """
            update chat_conversations
            set message_count = message_count + 1,
                first_message_at = coalesce(first_message_at, now()),
                last_message_at = now()
            where conversation_id = $1
            """,
            conversation_id,
        )
    return MessageItem(
        message_id=row["message_id"],
        conversation_id=row["conversation_id"],
        sender_id=row["sender_id"],
        body=body.body,
        sent_at=row["sent_at"],
    )


async def _assert_participant(
    db: SupabaseHandler, user_id: UUID, conversation_id: UUID
) -> None:
    row = await db.fetchrow(
        "select tenant_id, host_id from chat_conversations where conversation_id = $1",
        conversation_id,
    )
    if row is None:
        raise NotFound("chat.not_found", "Conversation not found")
    if user_id not in (row["tenant_id"], row["host_id"]):
        raise Forbidden("chat.forbidden", "You are not part of this conversation")
