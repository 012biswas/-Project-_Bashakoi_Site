"""Rating eligibility, creation (evidence derived server-side) and reports."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.core.errors import Conflict, Forbidden, NotFound, Unprocessable, map_db_error
from app.core.events import RATING_CREATED, REPORT_CREATED, bus
from app.core.notifications import notify
from app.modules.ratings import repo
from app.modules.ratings.schemas import (
    Eligibility,
    RatingCreate,
    RatingCreated,
    RatingItem,
    RatingsPage,
    ReportCreate,
    ReportCreated,
)
from app.modules.users.repo import is_blocked_either_way
from app.supabase_handler.handler import SupabaseHandler

EVIDENCE_COLUMN = {
    "tenancy": "tenancy_id",
    "booking": "booking_id",
    "conversation": "conversation_id",
    "inquiry": "inquiry_id",
}


def best_evidence(candidates: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Pick the strongest unrated interaction (highest level wins)."""
    if not candidates:
        return None
    return max(candidates, key=lambda c: repo.LEVEL_RANK[c["level"]])


async def _weights(db: SupabaseHandler) -> dict[str, float]:
    rows = await db.fetch(
        "select interaction_level::text as level, weight::float as weight from rating_weight_config"
    )
    return {r["level"]: r["weight"] for r in rows}


async def eligibility(
    db: SupabaseHandler, rater: UUID, ratee: UUID, listing_id: UUID | None
) -> tuple[Eligibility, dict[str, Any] | None]:
    if rater == ratee:
        return Eligibility(eligible=False, reason="self"), None
    if await is_blocked_either_way(db, rater, ratee):
        return Eligibility(eligible=False, reason="no_interaction"), None
    evidence = best_evidence(await repo.unrated_evidence(db, rater, ratee, listing_id))
    if evidence is None:
        reason = (
            "already_rated" if await repo.has_any_evidence(db, rater, ratee) else "no_interaction"
        )
        return Eligibility(eligible=False, reason=reason), None
    weight = (await _weights(db)).get(evidence["level"])
    return Eligibility(eligible=True, level=evidence["level"], weight=weight), evidence


async def create_rating(db: SupabaseHandler, rater: UUID, body: RatingCreate) -> RatingCreated:
    ratee_role = await repo.user_role(db, body.ratee_id)
    if ratee_role is None:
        raise NotFound("user.not_found", "User not found")
    status, evidence = await eligibility(db, rater, body.ratee_id, body.listing_id)
    if evidence is None:
        if status.reason == "already_rated":
            raise Conflict("rating.duplicate", "You have already rated this interaction")
        if status.reason == "self":
            raise Forbidden("rating.self", "You cannot rate yourself")
        raise Forbidden(
            "rating.no_interaction", "You can only rate people you have interacted with"
        )
    dims = await repo.dimension_ids(db, ratee_role)
    unknown = [code for code in body.scores if code not in dims]
    if unknown or any(not 1 <= v <= 5 for v in body.scores.values()):
        raise Unprocessable(
            "rating.invalid_scores",
            "Some rating categories are not valid",
            {"scores": ", ".join(unknown) or "scores must be 1 to 5"},
        )
    try:
        async with db.tx(rater) as conn:
            row = await repo.insert_rating(
                conn,
                rater,
                body.ratee_id,
                evidence["property_id"],
                body.overall_score,
                body.comment,
                evidence["level"],
                EVIDENCE_COLUMN[evidence["kind"]],
                evidence["evidence_id"],
            )
            await repo.insert_scores(
                conn, row["rating_id"], {dims[c]: v for c, v in body.scores.items()}
            )
    except Exception as exc:
        raise map_db_error(exc) from exc
    await bus.publish(RATING_CREATED, {"rating_id": row["rating_id"], "ratee_id": body.ratee_id})
    await notify(
        db,
        body.ratee_id,
        "rating_received",
        "You received a new rating",
        payload={"rating_id": str(row["rating_id"])},
    )
    return RatingCreated.model_validate(row)


async def list_ratings(
    db: SupabaseHandler, viewer: UUID, ratee: UUID, page: int, page_size: int
) -> RatingsPage:
    if not await repo.user_exists(db, ratee) or (
        viewer != ratee and await is_blocked_either_way(db, viewer, ratee)
    ):
        raise NotFound("user.not_found", "User not found")
    rows, total, rep = await repo.ratings_for(db, ratee, page_size, (page - 1) * page_size)
    return RatingsPage(
        items=[RatingItem.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
        weighted_avg=rep["weighted_avg"] if rep else None,
        rating_count=rep["rating_count"] if rep else 0,
    )


async def create_report(db: SupabaseHandler, reporter: UUID, body: ReportCreate) -> ReportCreated:
    if body.target_user_id == reporter:
        raise Unprocessable("report.self", "You cannot report yourself")
    if body.target_user_id and not await repo.user_exists(db, body.target_user_id):
        raise NotFound("user.not_found", "User not found")
    if body.target_listing_id and not await repo.listing_exists(db, body.target_listing_id):
        raise NotFound("listing.not_found", "Listing not found")
    try:
        row = await repo.insert_report(db, reporter, body.model_dump())
    except Exception as exc:
        raise map_db_error(exc) from exc
    await bus.publish(REPORT_CREATED, {"report_id": row["report_id"], "reporter_id": reporter})
    return ReportCreated.model_validate(row)
