"""The ONE listing filter model and SQL builder (rule R3).

Serves browse search, map markers, saved-search matching, "by ids" fetches, recommendation
candidates, the comparator and analytics drill-downs. Never write a second WHERE builder.
"""

from __future__ import annotations

from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.core.sqlbuilder import Sql, point

VIEWS = {"available": "v_available_listings", "upcoming": "v_upcoming_listings"}
SortKey = Literal["newest", "rent_asc", "rent_desc", "match", "distance", "rating"]

# Plain boolean restriction filters: query-param -> view column.
_ALLOW = {
    "allow_family": "family_allowed",
    "allow_bachelor": "bachelor_allowed",
    "allow_couples": "couples_allowed",
    "allow_students": "students_allowed",
    "allow_professionals": "professionals_allowed",
    "allow_pets": "pets_allowed",
    "allow_children": "children_allowed",
    "allow_smoking": "smoking_allowed",
}

# select-string templates. ``{match}`` becomes the recommendation score or NULL.
CARD_SELECT = (
    "v.listing_id, v.title, v.monthly_rent::float as monthly_rent, v.property_type, "
    "v.bedrooms, v.bathrooms, v.size_sqft, v.area_id, v.area_name, v.host_id, v.property_id, "
    "coalesce(hu.display_name, hu.full_name) as host_name, v.host_rating::float as host_rating, "
    "v.verification_status::text as verification_status, "
    "v.freshness_status::text as freshness_status, v.latitude, v.longitude, "
    "{match} as match_pct, {fav} as is_favorite, "
    "(select pm.storage_path from property_media pm where pm.property_id = v.property_id "
    "order by pm.is_cover desc, pm.sort_order, pm.uploaded_at limit 1) as cover_path"
)
MARKER_SELECT = (
    "v.listing_id, v.latitude, v.longitude, v.monthly_rent::float as monthly_rent, "
    "v.host_rating::float as host_rating, v.property_type"
)
COUNT_SELECT = "count(*)::int"


class ListingFilter(BaseModel):
    q: str | None = Field(default=None, max_length=100)
    ids: list[UUID] | None = None
    host_id: UUID | None = None
    area_ids: list[int] | None = None
    rent_min: float | None = Field(default=None, ge=0)
    rent_max: float | None = Field(default=None, ge=0)
    type_codes: list[str] | None = None
    bedrooms_min: int | None = Field(default=None, ge=0)
    bathrooms_min: int | None = Field(default=None, ge=0)
    size_min: int | None = Field(default=None, ge=0)
    size_max: int | None = Field(default=None, ge=0)
    furnishing: list[str] | None = None
    amenity_codes: list[str] | None = None
    allow_family: bool | None = None
    allow_bachelor: bool | None = None
    allow_couples: bool | None = None
    allow_students: bool | None = None
    allow_professionals: bool | None = None
    allow_pets: bool | None = None
    allow_children: bool | None = None
    allow_smoking: bool | None = None
    gender: Literal["male", "female"] | None = None
    near_lat: float | None = Field(default=None, ge=-90, le=90)
    near_lng: float | None = Field(default=None, ge=-180, le=180)
    radius_m: int | None = Field(default=None, gt=0, le=50000)
    bbox: str | None = Field(default=None, description="west,south,east,north")
    verified_only: bool | None = None
    min_host_rating: float | None = Field(default=None, ge=1, le=5)
    compatible_only: bool | None = None  # default: true when the viewer is a tenant
    source: Literal["available", "upcoming"] = "available"
    sort: SortKey = "newest"
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=50)
    # Legacy single-value aliases kept so existing links and pages keep working.
    area_id: int | None = None
    type_code: str | None = None

    @field_validator("bbox")
    @classmethod
    def _bbox_ok(cls, v: str | None) -> str | None:
        if v is None:
            return v
        parts = v.split(",")
        if len(parts) != 4:
            raise ValueError("bbox must be west,south,east,north")
        float_parts = [float(p) for p in parts]
        if float_parts[0] > float_parts[2] or float_parts[1] > float_parts[3]:
            raise ValueError("bbox corners are reversed")
        return v

    def stored(self) -> dict[str, Any]:
        """Filters worth saving (no paging, no source)."""
        raw = self.model_dump(exclude_none=True, mode="json")
        for key in ("page", "page_size", "source", "area_id", "type_code"):
            raw.pop(key, None)
        if self.sort == "newest":
            raw.pop("sort", None)
        return raw


def _like(text: str) -> str:
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def apply_filters(sql: Sql, f: ListingFilter, viewer_id: UUID | None, compat: bool) -> None:
    """Add every WHERE clause. Cheap filters first, ``fn_is_compatible`` last."""
    if viewer_id is not None:
        v = sql.ph(viewer_id)
        sql.raw(
            "NOT EXISTS (SELECT 1 FROM user_blocks b WHERE "
            f"(b.blocker_id = {v} AND b.blocked_id = v.host_id) OR "
            f"(b.blocker_id = v.host_id AND b.blocked_id = {v}))"
        )
    if f.ids:
        sql.add("v.listing_id = ANY({}::uuid[])", f.ids)
    if f.host_id:
        sql.add("v.host_id = {}", f.host_id)
    area_ids = list(f.area_ids or []) + ([f.area_id] if f.area_id is not None else [])
    if area_ids:
        sql.add("v.area_id = ANY({}::int[])", area_ids)
    types = list(f.type_codes or []) + ([f.type_code] if f.type_code else [])
    if types:
        sql.add("v.property_type = ANY({}::text[])", types)
    if f.q:
        like = _like(f.q)
        sql.add("(v.title ILIKE {} OR v.area_name ILIKE {})", like, like)
    if f.rent_min is not None:
        sql.add("v.monthly_rent >= {}", f.rent_min)
    if f.rent_max is not None:
        sql.add("v.monthly_rent <= {}", f.rent_max)
    if f.bedrooms_min is not None:
        sql.add("v.bedrooms >= {}", f.bedrooms_min)
    if f.bathrooms_min is not None:
        sql.add("v.bathrooms >= {}", f.bathrooms_min)
    if f.size_min is not None:
        sql.add("v.size_sqft >= {}", f.size_min)
    if f.size_max is not None:
        sql.add("v.size_sqft <= {}", f.size_max)
    if f.furnishing:
        sql.add("v.furnishing::text = ANY({}::text[])", f.furnishing)
    if f.amenity_codes:
        sql.add(
            "v.property_id IN (SELECT pa.property_id FROM property_amenities pa "
            "JOIN amenities a ON a.amenity_id = pa.amenity_id WHERE a.code = ANY({}::text[]) "
            "GROUP BY pa.property_id HAVING count(*) = {})",
            f.amenity_codes,
            len(set(f.amenity_codes)),
        )
    for param, column in _ALLOW.items():
        if getattr(f, param) is True:
            sql.raw(f"v.{column} IS TRUE")
    if f.gender:
        sql.add("v.gender_policy::text = ANY({}::text[])", ["any", f"{f.gender}_only"])
    if f.near_lat is not None and f.near_lng is not None:
        lng, lat = sql.ph(f.near_lng), sql.ph(f.near_lat)
        radius = sql.ph(f.radius_m or 2000)
        sql.raw(f"ST_DWithin(v.location, {point(lng, lat)}, {radius})")
    if f.bbox:
        w, s, e, n = (float(p) for p in f.bbox.split(","))
        sql.add("v.location && ST_MakeEnvelope({}, {}, {}, {}, 4326)::geography", w, s, e, n)
    if f.verified_only:
        sql.raw("v.verification_status = 'verified'")
    if f.min_host_rating is not None:
        sql.add("v.host_rating >= {}", f.min_host_rating)
    if compat and viewer_id is not None:
        sql.add("fn_is_compatible({}, v.listing_id)", viewer_id)


def _order(sql: Sql, f: ListingFilter, tenant: bool) -> str:
    newest = (
        "v.available_since DESC NULLS LAST, v.listing_id"
        if f.source == "available"
        else "v.expected_available_date ASC, v.listing_id"
    )
    if f.sort == "rent_asc":
        return "v.monthly_rent ASC, v.listing_id"
    if f.sort == "rent_desc":
        return "v.monthly_rent DESC, v.listing_id"
    if f.sort == "rating":
        return "v.host_rating DESC NULLS LAST, v.listing_id"
    if f.sort == "match" and tenant:
        return "r.score DESC NULLS LAST, v.listing_id"
    if f.sort == "distance" and f.near_lat is not None and f.near_lng is not None:
        lng, lat = sql.ph(f.near_lng), sql.ph(f.near_lat)
        return f"ST_Distance(v.location, {point(lng, lat)}), v.listing_id"
    return newest


def listing_query(
    f: ListingFilter,
    viewer: dict[str, Any] | None,
    select: str,
    *,
    order: bool = True,
    paginate: bool = True,
    limit: int | None = None,
) -> tuple[str, list[Any]]:
    """Build ``SELECT <select> FROM <view> v ... WHERE ... [ORDER BY] [LIMIT/OFFSET]``."""
    viewer_id = viewer["id"] if viewer else None
    tenant = bool(viewer) and viewer["role"] == "tenant"
    compat = tenant and f.compatible_only is not False and f.source == "available"
    sql = Sql()
    joins = ""
    if "hu." in select:
        joins += " LEFT JOIN users hu ON hu.id = v.host_id"
    want_match = "{match}" in select or (order and f.sort == "match")
    if tenant and want_match:
        t = sql.ph(viewer_id)
        joins += (
            f" LEFT JOIN recommendations r ON r.listing_id = v.listing_id "
            f"AND r.tenant_id = {t} AND r.model_id IS NULL"
        )
    match = "r.score::float" if "LEFT JOIN recommendations" in joins else "NULL::float"
    fav = "false"
    if tenant and "{fav}" in select:
        fav = (
            "EXISTS (SELECT 1 FROM favorite_listings fl WHERE fl.listing_id = v.listing_id "
            f"AND fl.tenant_id = {sql.ph(viewer_id)})"
        )
    apply_filters(sql, f, viewer_id, compat)
    chosen = select.replace("{match}", match).replace("{fav}", fav)
    parts = [f"SELECT {chosen} FROM {VIEWS[f.source]} v{joins}"]
    parts.append(sql.where())
    if order:
        parts.append("ORDER BY " + _order(sql, f, tenant))
    if limit is not None:
        parts.append(f"LIMIT {int(limit)}")
    elif paginate:
        lim, off = sql.ph(f.page_size), sql.ph((f.page - 1) * f.page_size)
        parts.append(f"LIMIT {lim} OFFSET {off}")
    return " ".join(p for p in parts if p), sql.params
