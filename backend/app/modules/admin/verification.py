"""NID verification. The ID image lives only in a private temp bucket until an admin decides.

Nothing about the document is stored in the database or logged: only the request status and the
host's ``verification_status`` persist (NFR-06).
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.core.config import settings
from app.core.errors import Conflict, NotFound, map_db_error
from app.core.notifications import notify
from app.modules.admin.audit import audited
from app.modules.admin.schemas import (
    DocumentUrl,
    VerificationDecision,
    VerificationRequestItem,
    VerificationStatus,
)
from app.modules.listings.media import normalise_image
from app.supabase_handler.handler import SupabaseHandler

URL_TTL = 60
_SELECT = """
select v.request_id, v.host_id, coalesce(u.display_name, u.full_name) as host_name,
       v.status::text as status, v.submitted_at, v.reviewed_at, v.reviewer_note
from verification_requests v join users u on u.id = v.host_id
"""


def object_path(request_id: UUID) -> str:
    return f"{request_id}/nid"


async def submit(db: SupabaseHandler, host_id: UUID, data: bytes) -> VerificationStatus:
    state = await db.fetchval(
        "select verification_status::text from hosts where user_id = $1", host_id
    )
    if state in ("pending", "verified"):
        raise Conflict("verification.exists", f"Your verification is already {state}")
    clean, mime, _ = await normalise_image(data, settings.max_media_bytes)
    try:
        async with db.tx(host_id) as conn:
            request_id = await conn.fetchval(
                "insert into verification_requests (host_id) values ($1) returning request_id",
                host_id,
            )
            await conn.execute(
                "update hosts set verification_status = 'pending' where user_id = $1", host_id
            )
            await db.storage.upload(settings.nid_bucket, object_path(request_id), clean, mime)
    except Exception as exc:  # the upload raising rolls the rows back too
        raise map_db_error(exc) from exc
    return await my_status(db, host_id)


async def my_status(db: SupabaseHandler, host_id: UUID) -> VerificationStatus:
    state = await db.fetchval(
        "select verification_status::text from hosts where user_id = $1", host_id
    )
    latest = await db.fetchrow(
        _SELECT + " where v.host_id = $1 order by v.submitted_at desc limit 1", host_id
    )
    return VerificationStatus(
        verification_status=state or "unverified",
        latest_request=VerificationRequestItem.model_validate(latest) if latest else None,
    )


async def list_requests(
    db: SupabaseHandler, status: str | None, limit: int, offset: int
) -> tuple[list[dict[str, Any]], int]:
    where, args = ("where v.status = $1::review_status", [status]) if status else ("", [])
    total = await db.fetchval(f"select count(*)::int from verification_requests v {where}", *args)
    n = len(args)
    rows = await db.fetch(
        f"{_SELECT} {where} order by v.submitted_at desc limit ${n + 1} offset ${n + 2}",
        *args, limit, offset,
    )  # fmt: skip
    return rows, total


async def document_url(db: SupabaseHandler, request_id: UUID) -> DocumentUrl:
    status = await db.fetchval(
        "select status::text from verification_requests where request_id = $1", request_id
    )
    if status is None:
        raise NotFound("verification.not_found", "Request not found")
    if status != "pending":
        raise Conflict("verification.closed", "This request has already been decided")
    url = await db.storage.signed_url(settings.nid_bucket, object_path(request_id), URL_TTL)
    return DocumentUrl(url=url, expires_in=URL_TTL)


@audited("verification.decide", "verification_request", entity_arg="request_id")
async def decide(
    db: SupabaseHandler, admin: dict[str, Any], request_id: UUID, body: VerificationDecision
) -> VerificationRequestItem:
    row = await db.fetchrow(
        "select host_id, status::text as status from verification_requests where request_id = $1",
        request_id,
    )
    if row is None:
        raise NotFound("verification.not_found", "Request not found")
    if row["status"] != "pending":
        raise Conflict("verification.closed", "This request has already been decided")
    decision = "approved" if body.approve else "rejected"
    host_state = "verified" if body.approve else "rejected"
    async with db.tx(admin["id"]) as conn:
        await conn.execute(
            "update verification_requests set status = $2::review_status, reviewed_by = $3, "
            "reviewed_at = now(), reviewer_note = $4 where request_id = $1",
            request_id, decision, admin["id"], body.note,
        )  # fmt: skip
        await conn.execute(
            "update hosts set verification_status = $2::verification_status, "
            "verified_at = case when $2 = 'verified' then now() else null end where user_id = $1",
            row["host_id"], host_state,
        )  # fmt: skip
    # Delete the document in the same call; the bucket lifecycle is only a backstop.
    try:
        await db.storage.delete(settings.nid_bucket, object_path(request_id))
    except Exception:
        pass
    await notify(db, row["host_id"], "moderation", f"Verification {decision}", body.note)
    item = await db.fetchrow(_SELECT + " where v.request_id = $1", request_id)
    return VerificationRequestItem.model_validate(item)
