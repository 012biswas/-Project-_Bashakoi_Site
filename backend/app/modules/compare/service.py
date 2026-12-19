"""Generic side-by-side comparison. Three row providers feed one assembler."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any
from uuid import UUID

from app.core.errors import Forbidden, NotFound, Unprocessable, map_db_error
from app.modules.browse.filters import ListingFilter, listing_query
from app.modules.browse.service import signed_url
from app.modules.compare import repo
from app.modules.compare.schemas import (
    CompareColumn,
    CompareRequest,
    CompareResponse,
    CompareRow,
    ComparisonCreate,
    ComparisonSet,
)
from app.modules.privilege.schemas import Cap, Tier
from app.modules.privilege.service import has_cap, redact, tier_for
from app.supabase_handler.handler import SupabaseHandler

# (key, label, best rule) — "min" = lowest wins, "max" = highest wins, None = no winner
LISTING_ROWS: list[tuple[str, str, str | None]] = [
    ("monthly_rent", "Monthly rent (৳)", "min"),
    ("security_deposit", "Security deposit (৳)", "min"),
    ("service_charge", "Service charge (৳)", "min"),
    ("rent_per_sqft", "Rent per sq ft (৳)", "min"),
    ("size_sqft", "Size (sq ft)", "max"),
    ("bedrooms", "Bedrooms", "max"),
    ("bathrooms", "Bathrooms", "max"),
    ("balconies", "Balconies", "max"),
    ("amenity_count", "Amenities", "max"),
    ("host_rating", "Host rating", "max"),
    ("days_on_market", "Days on market", None),
    ("area_name", "Area", None),
    ("property_type", "Type", None),
    ("furnishing", "Furnishing", None),
    ("floor_number", "Floor", None),
    ("utilities_included", "Utilities included", None),
    ("pets_allowed", "Pets allowed", None),
    ("family_allowed", "Families allowed", None),
    ("bachelor_allowed", "Bachelors allowed", None),
    ("verification_status", "Verification", None),
]
HOST_ROWS: list[tuple[str, str, str | None]] = [
    ("rating", "Rating", "max"),
    ("rating_count", "Number of ratings", "max"),
    ("active_listings", "Active listings", "max"),
    ("is_verified", "Verified", None),
]
TENANT_ROWS: list[tuple[str, str, str | None]] = [
    ("rating", "Rating", "max"),
    ("rating_count", "Number of ratings", "max"),
    ("occupation", "Occupation", None),
    ("household_type", "Household", None),
    ("household_size", "Household size", None),
    ("has_pets", "Has pets", None),
    ("has_children", "Has children", None),
    ("smokes", "Smokes", None),
    ("is_verified", "Verified", None),
]


def best_index(values: list[Any], rule: str | None) -> int | None:
    """Index of the winning value, or None when there is no rule, no numbers, or a tie."""
    if rule is None:
        return None
    numeric = [(i, v) for i, v in enumerate(values) if isinstance(v, int | float) and v is not None]
    if len(numeric) < 2:
        return None
    pick: Callable[..., Any] = min if rule == "min" else max
    winner = pick(v for _, v in numeric)
    winners = [i for i, v in numeric if v == winner]
    return winners[0] if len(winners) == 1 else None


def assemble(
    ids: list[UUID],
    rows_by_id: dict[UUID, dict[str, Any]],
    specs: list[tuple[str, str, str | None]],
) -> list[CompareRow]:
    out = []
    for key, label, rule in specs:
        values = [rows_by_id[i].get(key) for i in ids]
        if all(v is None for v in values):
            continue  # nothing to show for this row (e.g. hidden by privilege tier)
        out.append(
            CompareRow(key=key, label=label, values=values, best_index=best_index(values, rule))
        )
    return out


async def _listing_provider(
    db: SupabaseHandler, ids: list[UUID], viewer: dict[str, Any]
) -> tuple[dict[UUID, dict[str, Any]], dict[UUID, tuple[str, str | None]]]:
    f = ListingFilter(ids=ids, compatible_only=False, page_size=len(ids))
    sql, params = listing_query(f, viewer, repo.LISTING_COMPARE_SELECT)
    rows = {r["listing_id"]: r for r in await db.fetch(sql, *params)}
    heads = {}
    for lid, r in rows.items():
        heads[lid] = (r["title"], await signed_url(db, r.pop("cover_path", None)))
    return rows, heads


async def _people_provider(
    db: SupabaseHandler, ids: list[UUID], viewer: dict[str, Any], kind: str
) -> tuple[dict[UUID, dict[str, Any]], dict[UUID, tuple[str, str | None]]]:
    if kind == "host":
        fetched = await repo.host_rows(db, ids, viewer["id"])
    else:
        if viewer["role"] != "host" and not has_cap(viewer, Cap.TENANT_BROWSE):
            raise Forbidden("auth.forbidden", "Only hosts can compare tenants")
        fetched = await repo.tenant_rows(db, ids, viewer["id"])
    rows: dict[UUID, dict[str, Any]] = {}
    for r in fetched:
        tier = await tier_for(db, viewer, r["id"], kind)
        tier = Tier.MATCHED if tier == Tier.PUBLIC and kind == "tenant" else tier
        rows[r["id"]] = redact("person", r, viewer, tier) | {
            k: r[k] for k in ("active_listings",) if k in r
        }
    return rows, {pid: (r["name"], r.get("avatar_url")) for pid, r in rows.items()}


async def compare(
    db: SupabaseHandler, viewer: dict[str, Any], body: CompareRequest
) -> CompareResponse:
    ids = list(dict.fromkeys(body.ids))
    if len(ids) < 2:
        raise Unprocessable("compare.too_few", "Pick at least two different items to compare")
    if body.kind == "listing":
        rows, heads = await _listing_provider(db, ids, viewer)
        specs = LISTING_ROWS
    else:
        rows, heads = await _people_provider(db, ids, viewer, body.kind)
        specs = HOST_ROWS if body.kind == "host" else TENANT_ROWS
    missing = [i for i in ids if i not in rows]
    if missing:
        raise NotFound("compare.not_found", "Some of these items are no longer available")
    return CompareResponse(
        kind=body.kind,
        columns=[CompareColumn(id=i, title=heads[i][0], photo=heads[i][1]) for i in ids],
        rows=assemble(ids, rows, specs),
    )


async def list_sets(db: SupabaseHandler, user_id: UUID) -> list[ComparisonSet]:
    return [ComparisonSet.model_validate(r) for r in await repo.list_sets(db, user_id)]


async def save_set(db: SupabaseHandler, user_id: UUID, body: ComparisonCreate) -> ComparisonSet:
    try:
        set_id = await repo.create_set(db, user_id, body.name, body.kind, body.ids)
    except Exception as exc:
        raise map_db_error(exc) from exc
    return next(s for s in await list_sets(db, user_id) if s.comparison_id == set_id)


async def delete_set(db: SupabaseHandler, user_id: UUID, set_id: UUID) -> None:
    await repo.delete_set(db, user_id, set_id)
