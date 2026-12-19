from uuid import uuid4

from app.modules.browse.filters import MARKER_SELECT, ListingFilter, listing_query
from app.modules.map.service import MAX_MARKERS


def test_marker_query_uses_shared_builder_with_bbox_and_cap() -> None:
    viewer = {"id": uuid4(), "role": "tenant"}
    f = ListingFilter(bbox="90.3,23.7,90.5,23.9", rent_max=30000)
    sql, params = listing_query(f, viewer, MARKER_SELECT, limit=MAX_MARKERS + 1)
    assert "ST_MakeEnvelope" in sql and sql.rstrip().endswith("LIMIT 501")
    assert 30000 in params


def test_filter_parity_between_map_and_browse() -> None:
    """Same filter => identical WHERE clause text and parameters (one builder)."""
    viewer = {"id": uuid4(), "role": "tenant"}
    f = ListingFilter(area_ids=[1], rent_min=5000, amenity_codes=["lift"])
    a, pa = listing_query(f, viewer, "count(*)", order=False, paginate=False)
    b, pb = listing_query(f, viewer, MARKER_SELECT, order=False, paginate=False)
    assert a.split("WHERE", 1)[1] == b.split("WHERE", 1)[1]
    assert pa == pb
