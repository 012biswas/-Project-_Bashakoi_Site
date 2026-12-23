"""Admin console logic: tables, reports workflow, moderation, listing verification, imports."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.core import deps
from app.core.errors import Forbidden, NotFound, Unprocessable, map_db_error
from app.core.notifications import notify
from app.core.pagination import Page
from app.modules.admin import repo
from app.modules.admin.audit import audited
from app.modules.admin.schemas import (
    AdminInteraction,
    AdminReport,
    AdminTransaction,
    AdminUser,
    AuditEntry,
    ImportResult,
    ListingVerify,
    ModerationCreate,
    ModerationResult,
    Overview,
    ReportUpdate,
)
from app.modules.listings.importer import import_rows, parse_csv
from app.supabase_handler.handler import SupabaseHandler

# action -> resulting account_status (user targets)
USER_STATUS = {
    "warning": "warned",
    "suspension": "suspended",
    "blacklist": "blacklisted",
    "removal": "removed",
    "restoration": "active",
}
LISTING_ACTIONS = {"removal", "restoration"}


def _page(rows: list[dict[str, Any]], total: int, page: int, size: int, model: Any) -> Page[Any]:
    return Page(
        items=[model.model_validate(r) for r in rows], total=total, page=page, page_size=size
    )


async def overview(db: SupabaseHandler) -> Overview:
    return Overview.model_validate(await repo.overview(db))


async def users(db, role, status, q, page, size) -> Page[AdminUser]:  # noqa: ANN001
    rows, total = await repo.users(db, role, status, q, size, (page - 1) * size)
    return _page(rows, total, page, size, AdminUser)


async def interactions(db, status, page, size) -> Page[AdminInteraction]:  # noqa: ANN001
    rows, total = await repo.interactions(db, status, size, (page - 1) * size)
    return _page(rows, total, page, size, AdminInteraction)


async def transactions(db, kind, page, size) -> Page[AdminTransaction]:  # noqa: ANN001
    rows, total = await repo.transactions(db, kind, size, (page - 1) * size)
    return _page(rows, total, page, size, AdminTransaction)


async def reports(db, status, page, size) -> Page[AdminReport]:  # noqa: ANN001
    rows, total = await repo.reports(db, status, size, (page - 1) * size)
    return _page(rows, total, page, size, AdminReport)


async def audit_log(db, entity_type, actor_id, page, size) -> Page[AuditEntry]:  # noqa: ANN001
    rows, total = await repo.audit_log(db, entity_type, actor_id, size, (page - 1) * size)
    return _page(rows, total, page, size, AuditEntry)


@audited("report.update", "report", entity_arg="report_id")
async def update_report(
    db: SupabaseHandler, admin: dict[str, Any], report_id: UUID, body: ReportUpdate
) -> AdminReport:
    if await repo.get_report(db, report_id) is None:
        raise NotFound("report.not_found", "Report not found")
    await repo.update_report(
        db,
        report_id,
        body.status,
        admin["id"] if body.assign_to_me else None,
        body.resolution_note,
    )
    return AdminReport.model_validate(await repo.get_report(db, report_id))


@audited("moderation.apply", "moderation_action")
async def apply_moderation(
    db: SupabaseHandler, admin: dict[str, Any], body: ModerationCreate
) -> ModerationResult:
    new_status: str | None = None
    if body.target_user_id:
        target = await repo.user_brief(db, body.target_user_id)
        if target is None:
            raise NotFound("user.not_found", "User not found")
        if target["role"] == "admin" or target["id"] == admin["id"]:
            raise Forbidden("moderation.protected", "Admin accounts cannot be moderated here")
        new_status = USER_STATUS[body.action_type]
    else:
        if body.action_type not in LISTING_ACTIONS:
            raise Unprocessable(
                "moderation.invalid_action", "Listings can only be removed or restored"
            )
        if not await repo.listing_exists(db, body.target_listing_id):
            raise NotFound("listing.not_found", "Listing not found")
    try:
        async with db.tx(admin["id"]) as conn:
            action_id = await repo.insert_action(
                conn, body.action_type, body.target_user_id, body.target_listing_id,
                admin["id"], body.report_id, body.reason, body.expires_at,
            )  # fmt: skip
            if new_status:
                await repo.apply_user_status(conn, body.target_user_id, new_status)
            else:
                await repo.set_listing_deleted(
                    conn, body.target_listing_id, body.action_type == "removal"
                )
            if body.report_id:
                await repo.resolve_report(conn, body.report_id)
    except Exception as exc:
        raise map_db_error(exc) from exc
    deps.clear_user_cache()  # a suspended user must be rejected on the very next request
    if body.target_user_id:
        await notify(
            db, body.target_user_id, "moderation", f"Account {body.action_type}", body.reason
        )
    return ModerationResult(
        action_id=action_id, action_type=body.action_type, new_account_status=new_status
    )


@audited("listing.verify", "listing", entity_arg="listing_id")
async def verify_listing(
    db: SupabaseHandler, admin: dict[str, Any], listing_id: UUID, body: ListingVerify
) -> ListingVerify:
    if not await repo.listing_exists(db, listing_id):
        raise NotFound("listing.not_found", "Listing not found")
    async with db.tx(admin["id"]) as conn:
        await repo.set_listing_verification(conn, listing_id, body.verified)
    return body


@audited("import.csv", "data_collection_batch")
async def import_csv(
    db: SupabaseHandler, admin: dict[str, Any], text: str, source_name: str, method: str
) -> ImportResult:
    rows = parse_csv(text)
    if not rows:
        raise Unprocessable("import.empty", "The file has no rows")
    return ImportResult.model_validate(await import_rows(db, rows, source_name, method))  # type: ignore[arg-type]
