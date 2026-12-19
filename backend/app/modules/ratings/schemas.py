"""Pydantic schemas for ratings, reputation and reports."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

InteractionLevel = Literal["chat_only", "booked", "handed_over", "settled_tenant"]
ReportType = Literal[
    "incorrect_info",
    "fake_listing",
    "unavailable",
    "misleading",
    "false_tenant_claim",
    "abusive_behavior",
    "other",
]


class Eligibility(BaseModel):
    eligible: bool
    level: InteractionLevel | None = None
    weight: float | None = None
    reason: str | None = None  # why not eligible: no_interaction | already_rated | self


class RatingCreate(BaseModel):
    """The client never sends evidence or interaction level; the server derives both."""

    ratee_id: UUID
    listing_id: UUID | None = None
    overall_score: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=1000)
    scores: dict[str, int] = {}


class RatingCreated(BaseModel):
    rating_id: UUID
    interaction_level: InteractionLevel
    weight: float


class RatingItem(BaseModel):
    rating_id: UUID
    rater_id: UUID
    rater_name: str
    overall_score: int
    comment: str | None = None
    interaction_level: InteractionLevel
    weight: float
    scores: dict[str, int] = {}
    created_at: datetime


class RatingsPage(BaseModel):
    items: list[RatingItem]
    total: int
    page: int
    page_size: int
    weighted_avg: float | None = None
    rating_count: int = 0


class ReportCreate(BaseModel):
    target_listing_id: UUID | None = None
    target_user_id: UUID | None = None
    report_type: ReportType
    description: str | None = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def _one_target(self) -> "ReportCreate":
        if (self.target_listing_id is None) == (self.target_user_id is None):
            raise ValueError("send exactly one of target_listing_id or target_user_id")
        return self


class ReportCreated(BaseModel):
    report_id: UUID
    status: str
