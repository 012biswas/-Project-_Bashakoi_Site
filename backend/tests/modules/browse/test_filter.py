from app.modules.browse.service import build_browse_filter


def test_browse_filter_empty() -> None:
    sql = build_browse_filter()
    assert sql.where() == ""
    assert sql.params == []


def test_browse_filter_combined() -> None:
    sql = build_browse_filter(
        area_id=2,
        rent_min=10000,
        rent_max=25000,
        bedrooms_min=2,
        type_code="flat_apartment",
    )
    where = sql.where()
    assert "v.area_id = $1" in where
    assert "v.monthly_rent >= $2" in where
    assert "v.monthly_rent <= $3" in where
    assert "v.bedrooms >= $4" in where
    assert "v.property_type = $5" in where
    assert sql.params == [2, 10000, 25000, 2, "flat_apartment"]
