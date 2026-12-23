"""Pydantic schemas for the admin console."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

ReportStatus = Literal["open", "under_review", "escalated", "resolved", "dismissed"]
ActionType = Literal["warning", "suspension", "blacklist", "removal", "restoration"]


class Overview(BaseModel):
    users_by_role: dict[str, int]
    users_by_status: dict[str, int]
    active_listings: int
    open_reports: int
    pending_verifications: int
    active_bookings: int
    active_tenancies: int
    inquiries_last_7_days: int
    messages_last_7_days: int


class AdminUser(BaseModel):
    id: UUID
    role: str
    full_name: str
    email: str | None = None
    account_status: str
    created_at: datetime
    rating: float | None = None
    rating_count: int | None = None
    verification_status: str | None = None


class AdminInteraction(BaseModel):
    inquiry_id: UUID
    listing_id: UUID
    listing_title: str
    tenant_id: UUID
    tenant_name: str
    host_id: UUID | None = None
    host_name: str | None = None
    status: str
    message_count: int = 0
    created_at: datetime


class AdminTransaction(BaseModel):
    kind: Literal["booking", "tenancy"]
    id: UUID
    listing_id: UUID
    listing_title: str
    tenant_id: UUID
    tenant_name: str
    status: str
    amount: float | None = None
    created_at: datetime


class AdminReport(BaseModel):
    report_id: UUID
    reporter_id: UUID
    reporter_name: str
    target_listing_id: UUID | None = None
    target_listing_title: str | None = None
    target_user_id: UUID | None = None
    target_user_name: str | None = None
    report_type: str
    description: str | None = None
    status: str
    assigned_admin_id: UUID | None = None
    resolution_note: str | None = None
    created_at: datetime
    resolved_at: datetime | None = None


class ReportUpdate(BaseModel):
    status: ReportStatus | None = None
    assign_to_me: bool = False
    resolution_note: str | None = Field(default=None, max_length=1000)


class ModerationCreate(BaseModel):
    action_type: ActionType
    target_user_id: UUID | None = None
    target_listing_id: UUID | None = None
    report_id: UUID | None = None
    reason: str = Field(min_length=3, max_length=500)
    expires_at: datetime | None = None

    @model_validator(mode="after")
    def _one_target(self) -> "ModerationCreate":
        if (self.target_user_id is None) == (self.target_listing_id is None):
            raise ValueError("send exactly one of target_user_id or target_listing_id")
        return self


class ModerationResult(BaseModel):
    action_id: UUID
    action_type: str
    new_account_status: str | None = None


class AuditEntry(BaseModel):
    log_id: int
    actor_id: UUID | None = None
    actor_name: str | None = None
    action: str
    entity_type: str
    entity_id: str | None = None
    details: dict[str, Any] | None = None
    created_at: datetime


class VerificationRequestItem(BaseModel):
    request_id: UUID
    host_id: UUID
    host_name: str
    status: str
    submitted_at: datetime
    reviewed_at: datetime | None = None
    reviewer_note: str | None = None


class VerificationDecision(BaseModel):
    approve: bool
    note: str | None = Field(default=None, max_length=500)


class DocumentUrl(BaseModel):
    url: str
    expires_in: int


class VerificationStatus(BaseModel):
    verification_status: str
    latest_request: VerificationRequestItem | None = None


class ListingVerify(BaseModel):
    verified: bool = True


class ImportResult(BaseModel):
    batch_id: int
    imported: int
    skipped: int
    errors: list[dict[str, Any]] = []
