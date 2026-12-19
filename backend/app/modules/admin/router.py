"""HTTP routes for administration, moderation and verification."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile

from app.core.deps import get_db, pagination_params
from app.core.pagination import Page, PageParams
from app.modules.admin import service, verification
from app.modules.admin.schemas import (
    AdminInteraction,
    AdminReport,
    AdminTransaction,
    AdminUser,
    AuditEntry,
    DocumentUrl,
    ImportResult,
    ListingVerify,
    ModerationCreate,
    ModerationResult,
    Overview,
    ReportUpdate,
    VerificationDecision,
    VerificationRequestItem,
    VerificationStatus,
)
from app.modules.privilege.schemas import Cap
from app.modules.privilege.service import require
from app.supabase_handler.handler import SupabaseHandler

router = APIRouter(tags=["admin"])
METHOD_PATTERN = "^(provider_upload|manual|scraping|ocr|api_import)$"

Db = Annotated[SupabaseHandler, Depends(get_db)]
Admin = Annotated[dict[str, Any], Depends(require(Cap.ADMIN))]
Host = Annotated[dict[str, Any], Depends(require(Cap.LISTING_CREATE))]
Paging = Annotated[PageParams, Depends(pagination_params)]


@router.get("/admin/overview", response_model=Overview, operation_id="admin_overview")
async def overview(_admin: Admin, db: Db) -> Overview:
    return await service.overview(db)


@router.get("/admin/users", response_model=Page[AdminUser], operation_id="admin_users")
async def users(
    _admin: Admin, db: Db, page: Paging, role: str | None = None, status: str | None = None,
    q: str | None = None,
) -> Page[AdminUser]:  # fmt: skip
    return await service.users(db, role, status, q, page.page, page.page_size)


@router.get(
    "/admin/interactions", response_model=Page[AdminInteraction], operation_id="admin_interactions"
)
async def interactions(
    _admin: Admin, db: Db, page: Paging, status: str | None = None
) -> Page[AdminInteraction]:
    return await service.interactions(db, status, page.page, page.page_size)


@router.get(
    "/admin/transactions", response_model=Page[AdminTransaction], operation_id="admin_transactions"
)
async def transactions(
    _admin: Admin,
    db: Db,
    page: Paging,
    kind: Annotated[str | None, Query(pattern="^(booking|tenancy)$")] = None,
) -> Page[AdminTransaction]:  # fmt: skip
    return await service.transactions(db, kind, page.page, page.page_size)


@router.get("/admin/reports", response_model=Page[AdminReport], operation_id="admin_reports")
async def reports(
    _admin: Admin, db: Db, page: Paging, status: str | None = None
) -> Page[AdminReport]:
    return await service.reports(db, status, page.page, page.page_size)


@router.patch(
    "/admin/reports/{report_id}", response_model=AdminReport, operation_id="admin_update_report"
)
async def update_report(report_id: UUID, body: ReportUpdate, admin: Admin, db: Db) -> AdminReport:
    return await service.update_report(db, admin, report_id=report_id, body=body)


@router.post(
    "/admin/moderation-actions", response_model=ModerationResult, operation_id="admin_moderate"
)
async def moderate(body: ModerationCreate, admin: Admin, db: Db) -> ModerationResult:
    return await service.apply_moderation(db, admin, body=body)


@router.get("/admin/audit-log", response_model=Page[AuditEntry], operation_id="admin_audit_log")
async def audit_log(
    _admin: Admin,
    db: Db,
    page: Paging,
    entity_type: str | None = None,
    actor_id: UUID | None = None,
) -> Page[AuditEntry]:
    return await service.audit_log(db, entity_type, actor_id, page.page, page.page_size)


@router.get(
    "/admin/verification-requests",
    response_model=Page[VerificationRequestItem],
    operation_id="admin_verification_requests",
)
async def verification_requests(
    _admin: Admin, db: Db, page: Paging, status: str | None = None
) -> Page[VerificationRequestItem]:
    rows, total = await verification.list_requests(
        db, status, page.page_size, (page.page - 1) * page.page_size
    )
    return Page(
        items=[VerificationRequestItem.model_validate(r) for r in rows],
        total=total, page=page.page, page_size=page.page_size,
    )  # fmt: skip


@router.get(
    "/admin/verification-requests/{request_id}/document",
    response_model=DocumentUrl,
    operation_id="admin_verification_document",
)
async def verification_document(request_id: UUID, _admin: Admin, db: Db) -> DocumentUrl:
    return await verification.document_url(db, request_id)


@router.post(
    "/admin/verification-requests/{request_id}/decision",
    response_model=VerificationRequestItem,
    operation_id="admin_verification_decide",
)
async def verification_decide(
    request_id: UUID, body: VerificationDecision, admin: Admin, db: Db
) -> VerificationRequestItem:
    return await verification.decide(db, admin, request_id=request_id, body=body)


@router.post(
    "/admin/listings/{listing_id}/verify",
    response_model=ListingVerify,
    operation_id="admin_verify_listing",
)
async def verify_listing(
    listing_id: UUID, body: ListingVerify, admin: Admin, db: Db
) -> ListingVerify:
    return await service.verify_listing(db, admin, listing_id=listing_id, body=body)


@router.post("/admin/imports", response_model=ImportResult, operation_id="admin_import_csv")
async def import_csv(
    admin: Admin,
    db: Db,
    file: Annotated[UploadFile, File(...)],
    source_name: Annotated[str, Form(min_length=1, max_length=120)],
    method: Annotated[str, Form(pattern=METHOD_PATTERN)] = "manual",
) -> ImportResult:  # fmt: skip
    text = (await file.read()).decode("utf-8-sig", errors="replace")
    return await service.import_csv(db, admin, text, source_name, method)


@router.post(
    "/me/verification", response_model=VerificationStatus, operation_id="host_submit_verification"
)
async def submit_verification(
    host: Host, db: Db, file: Annotated[UploadFile, File(...)]
) -> VerificationStatus:
    return await verification.submit(db, host["id"], await file.read())


@router.get(
    "/me/verification", response_model=VerificationStatus, operation_id="host_verification_status"
)
async def verification_status(host: Host, db: Db) -> VerificationStatus:
    return await verification.my_status(db, host["id"])
