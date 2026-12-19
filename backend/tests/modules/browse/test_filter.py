"""Pure tests for ListingFilter / listing_query (no database)."""

from uuid import uuid4

import pytest

from app.modules.browse.filters import CARD_SELECT, COUNT_SELECT, ListingFilter, listing_query

TENANT = {"id": uuid4(), "role": "tenant"}
HOST = {"id": uuid4(), "role": "host"}


def build(f: ListingFilter, viewer=TENANT, select=COUNT_SELECT, **kw):
    return listing_query(f, viewer, select, **kw)


def test_empty_filter_has_no_where_for_anonymous() -> None:
    sql, params = listing_query(ListingFilter(), None, COUNT_SELECT, order=False, paginate=False)
    assert "WHERE" not in sql and params == []


def test_every_value_is_a_bound_parameter() -> None:
    f = ListingFilter(rent_max=30000, bedrooms_min=2, q="mirpur'; drop table users;--")
    sql, params = build(f, paginate=False)
    assert "drop table" not in sql
    assert 30000 in params and 2 in params


def test_placeholders_match_params() -> None:
    f = ListingFilter(
        area_ids=[1, 2],
        type_codes=["flat_apartment"],
        rent_min=1,
        near_lat=23.8,
        near_lng=90.4,
        radius_m=2000,
        bbox="90,23,91,24",
        amenity_codes=["lift", "gym"],
    )
    sql, params = build(f, select=CARD_SELECT)
    import re

    used = {int(n) for n in re.findall(r"\$(\d+)", sql)}
    assert used == set(range(1, len(params) + 1))


def test_compatibility_is_last_and_tenant_only() -> None:
    f = ListingFilter(rent_max=1000)
    sql, _ = build(f, order=False, paginate=False)
    assert sql.rstrip().endswith("v.listing_id)")  # fn_is_compatible(..., v.listing_id) last
    assert sql.index("v.monthly_rent <=") < sql.index("fn_is_compatible")
    host_sql, _ = build(f, viewer=HOST, order=False, paginate=False)
    assert "fn_is_compatible" not in host_sql


def test_compatible_only_false_disables_compat() -> None:
    sql, _ = build(ListingFilter(compatible_only=False), order=False, paginate=False)
    assert "fn_is_compatible" not in sql


def test_blocks_applied_for_any_viewer() -> None:
    sql, _ = build(ListingFilter(), viewer=HOST, order=False, paginate=False)
    assert "user_blocks" in sql


def test_sort_match_joins_recommendations_for_tenant_only() -> None:
    sql, _ = build(ListingFilter(sort="match"), select=CARD_SELECT)
    assert "LEFT JOIN recommendations" in sql and "r.score DESC" in sql
    host_sql, _ = build(ListingFilter(sort="match"), viewer=HOST, select=CARD_SELECT)
    assert "recommendations" not in host_sql


def test_upcoming_source_uses_upcoming_view() -> None:
    sql, _ = build(ListingFilter(source="upcoming"), select=CARD_SELECT)
    assert "v_upcoming_listings" in sql and "fn_is_compatible" not in sql
    assert "expected_available_date" in sql


def test_pagination_offsets() -> None:
    _, params = build(ListingFilter(page=3, page_size=10), select=CARD_SELECT)
    assert params[-2:] == [10, 20]


def test_amenity_filter_requires_all() -> None:
    _, params = build(ListingFilter(amenity_codes=["lift", "gym", "lift"]), paginate=False)
    assert ["lift", "gym", "lift"] in params and 2 in params


def test_bbox_validation() -> None:
    with pytest.raises(ValueError):
        ListingFilter(bbox="1,2,3")
    with pytest.raises(ValueError):
        ListingFilter(bbox="91,23,90,24")


def test_stored_drops_paging_and_defaults() -> None:
    f = ListingFilter(rent_max=5000, page=4, sort="rent_asc", area_id=3)
    assert f.stored() == {"rent_max": 5000, "sort": "rent_asc"}


def test_legacy_aliases_merge() -> None:
    sql, params = build(ListingFilter(area_id=2, type_code="room"), paginate=False)
    assert [2] in params and ["room"] in params


def test_like_escape() -> None:
    _, params = build(ListingFilter(q="50%_off"), paginate=False)
    assert "%50\\%\\_off%" in params
