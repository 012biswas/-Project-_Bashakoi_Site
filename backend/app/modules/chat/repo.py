"""SQL for inquiries and chat."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.supabase_handler.handler import SupabaseHandler


async def listing_for_inquiry(db: SupabaseHandler, listing_id: UUID) -> dict[str, Any] | None:
    return await db.fetchrow(
        """
        select l.listing_id, l.title, p.host_id, hu.account_status::text as host_status
        from listings l
        join properties p on p.property_id = l.property_id
        left join users hu on hu.id = p.host_id
        where l.deleted_at is null
          and l.listing_id = $1
          and exists (select 1 from available_listings a where a.listing_id = l.listing_id
                      union all select 1 from upcoming_listings u where u.listing_id = l.listing_id
                      union all select 1 from occupied_listings o where o.listing_id = l.listing_id)
        """,
        listing_id,
    )


async def pending_inquiry_exists(db: SupabaseHandler, tenant_id: UUID, listing_id: UUID) -> bool:
    return bool(
        await db.fetchval(
            "select exists(select 1 from inquiries where tenant_id = $1 and listing_id = $2 "
            "and status = 'pending')",
            tenant_id,
            listing_id,
        )
    )


async def insert_inquiry(conn: Any, listing_id: UUID, tenant_id: UUID, message: str) -> UUID:
    return await conn.fetchval(
        "insert into inquiries (listing_id, tenant_id, message) values ($1, $2, $3) "
        "returning inquiry_id",
        listing_id,
        tenant_id,
        message,
    )


async def upsert_conversation(
    conn: Any, tenant_id: UUID, host_id: UUID, listing_id: UUID, inquiry_id: UUID
) -> UUID:
    return await conn.fetchval(
        """
        insert into chat_conversations (tenant_id, host_id, listing_id, inquiry_id, initiated_by)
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


async def insert_message(
    conn: Any, conversation_id: UUID, sender_id: UUID, cipher: tuple[bytes, bytes, int]
) -> dict[str, Any]:
    ciphertext, nonce, version = cipher
    row = await conn.fetchrow(
        """
        insert into chat_messages (conversation_id, sender_id, ciphertext, nonce, key_version)
        values ($1, $2, $3, $4, $5)
        returning message_id, conversation_id, sender_id, sent_at, read_at
        """,
        conversation_id,
        sender_id,
        ciphertext,
        nonce,
        version,
    )
    return dict(row)


async def inquiry_with_host(db: SupabaseHandler, inquiry_id: UUID) -> dict[str, Any] | None:
    return await db.fetchrow(
        """
        select i.inquiry_id, i.tenant_id, i.listing_id, i.status::text as status,
               p.host_id, l.title as listing_title,
               c.conversation_id
        from inquiries i
        join listings l on l.listing_id = i.listing_id
        join properties p on p.property_id = l.property_id
        left join chat_conversations c
          on c.tenant_id = i.tenant_id and c.host_id = p.host_id and c.listing_id = i.listing_id
        where i.inquiry_id = $1
        """,
        inquiry_id,
    )


async def set_inquiry_response(
    db: SupabaseHandler, inquiry_id: UUID, status: str, response: str | None
) -> None:
    await db.execute(
        "update inquiries set status = $2::inquiry_status, host_response = $3, "
        "responded_at = now() "
        "where inquiry_id = $1",
        inquiry_id,
        status,
        response,
    )


async def list_inquiries(db: SupabaseHandler, user_id: UUID) -> list[dict[str, Any]]:
    return await db.fetch(
        """
        select i.inquiry_id, i.listing_id, l.title as listing_title,
               i.tenant_id, coalesce(tu.display_name, tu.full_name) as tenant_name,
               p.host_id, coalesce(hu.display_name, hu.full_name) as host_name,
               i.message, i.status::text as status, i.host_response, i.created_at,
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


async def list_conversations(db: SupabaseHandler, user_id: UUID) -> list[dict[str, Any]]:
    return await db.fetch(
        """
        select c.conversation_id, c.listing_id, l.title as listing_title,
               case when c.tenant_id = $1 then c.host_id else c.tenant_id end as counterparty_id,
               case when c.tenant_id = $1 then coalesce(hu.display_name, hu.full_name)
                    else coalesce(tu.display_name, tu.full_name) end as counterparty_name,
               c.message_count, c.last_message_at,
               lm.ciphertext as last_cipher, lm.nonce as last_nonce, lm.key_version as last_version,
               (select count(*)::int from chat_messages m
                where m.conversation_id = c.conversation_id and m.sender_id <> $1
                  and m.read_at is null) as unread_count,
               i.status::text as inquiry_status
        from chat_conversations c
        left join listings l on l.listing_id = c.listing_id
        left join inquiries i on i.inquiry_id = c.inquiry_id
        join users tu on tu.id = c.tenant_id
        join users hu on hu.id = c.host_id
        left join lateral (
            select ciphertext, nonce, key_version from chat_messages m
            where m.conversation_id = c.conversation_id order by m.message_id desc limit 1) lm
          on true
        where (c.tenant_id = $1 or c.host_id = $1)
          and not exists (select 1 from user_blocks b
                          where (b.blocker_id = $1 and b.blocked_id =
                                   case when c.tenant_id = $1 then c.host_id else c.tenant_id end)
                             or (b.blocked_id = $1 and b.blocker_id =
                                   case when c.tenant_id = $1 then c.host_id else c.tenant_id end))
        order by coalesce(c.last_message_at, c.created_at) desc
        """,
        user_id,
    )


async def conversation_row(db: SupabaseHandler, conversation_id: UUID) -> dict[str, Any] | None:
    return await db.fetchrow(
        "select conversation_id, tenant_id, host_id, last_purged_at "
        "from chat_conversations where conversation_id = $1",
        conversation_id,
    )


async def message_rows(
    db: SupabaseHandler, conversation_id: UUID, before: int | None, limit: int
) -> list[dict[str, Any]]:
    return await db.fetch(
        """
        select message_id, conversation_id, sender_id, ciphertext, nonce, key_version,
               sent_at, read_at
        from chat_messages
        where conversation_id = $1 and ($2::bigint is null or message_id < $2)
        order by message_id desc limit $3
        """,
        conversation_id,
        before,
        limit,
    )


async def mark_read(db: SupabaseHandler, conversation_id: UUID, reader_id: UUID) -> int:
    result = await db.execute(
        "update chat_messages set read_at = now() "
        "where conversation_id = $1 and sender_id <> $2 and read_at is null",
        conversation_id,
        reader_id,
    )
    return int(result.rsplit(" ", 1)[-1])


async def account_status(db: SupabaseHandler, user_id: UUID) -> str | None:
    return await db.fetchval("select account_status::text from users where id = $1", user_id)


async def unread_message_notification_exists(
    db: SupabaseHandler, user_id: UUID, conversation_id: UUID
) -> bool:
    return bool(
        await db.fetchval(
            "select exists(select 1 from notifications where user_id = $1 and type = 'new_message' "
            "and not is_read and payload->>'conversation_id' = $2)",
            user_id,
            str(conversation_id),
        )
    )
