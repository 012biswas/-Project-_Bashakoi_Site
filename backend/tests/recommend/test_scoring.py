import pytest

from app.recommend import scoring
from app.recommend.scoring import WEIGHTS, score

LISTING = {
    "monthly_rent": 20000,
    "area_id": 1,
    "latitude": 23.82,
    "longitude": 90.36,
    "bedrooms": 2,
    "size_sqft": 900,
    "property_type": "flat_apartment",
    "furnishing": "semi_furnished",
    "host_rating": 4.0,
    "amenity_codes": ["lift", "gym"],
}
TENANT = {
    "budget_min": 15000,
    "budget_max": 25000,
    "preferred_area_ids": [1],
    "min_bedrooms": 2,
    "preferred_type_codes": ["flat_apartment"],
    "preferred_amenity_codes": ["lift"],
    "furnishing": "semi_furnished",
}


def test_perfect_match_is_high() -> None:
    value, breakdown = score(TENANT, LISTING)
    assert value > 90
    assert "behavior" not in breakdown  # cold start: component dropped


def test_weights_sum_to_one_and_breakdown_renormalised() -> None:
    assert sum(WEIGHTS.values()) == pytest.approx(1.0)
    _, breakdown = score(TENANT, LISTING)
    assert sum(c["weight"] for c in breakdown.values()) == pytest.approx(1.0, abs=0.01)


def test_closer_to_budget_scores_higher() -> None:
    inside, _ = score(TENANT, {**LISTING, "monthly_rent": 25000})
    over, _ = score(TENANT, {**LISTING, "monthly_rent": 29000})
    far, _ = score(TENANT, {**LISTING, "monthly_rent": 40000})
    assert inside > over > far


def test_budget_decays_to_zero_at_30_percent_over() -> None:
    assert scoring.budget_score({"budget_max": 20000}, {"monthly_rent": 26000}) == 0.0
    assert scoring.budget_score({"budget_max": 20000}, {"monthly_rent": 23000}) == pytest.approx(
        0.5
    )


def test_nearby_area_beats_far_area() -> None:
    t = {"preferred_area_ids": [9], "preferred_centroids": [(23.82, 90.36)]}
    near = scoring.area_score(t, {"area_id": 2, "latitude": 23.83, "longitude": 90.37})
    far = scoring.area_score(t, {"area_id": 3, "latitude": 23.70, "longitude": 90.50})
    assert near > far and 0 <= far <= 1


def test_components_without_preferences_do_not_count() -> None:
    value, breakdown = score({"budget_max": 20000}, LISTING)
    assert set(breakdown) == {"budget", "reputation"}
    assert 0 <= value <= 100


def test_missing_host_rating_is_neutral() -> None:
    assert scoring.reputation_score({}, {"host_rating": None}) == 0.5
    assert scoring.reputation_score({}, {"host_rating": 5}) == 1.0


def test_furnishing_adjacent_is_half() -> None:
    assert (
        scoring.furnishing_score({"furnishing": "furnished"}, {"furnishing": "semi_furnished"})
        == 0.5
    )
    assert (
        scoring.furnishing_score({"furnishing": "furnished"}, {"furnishing": "unfurnished"}) == 0.0
    )


def test_behavior_seam_is_pluggable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(scoring, "behavior_component", lambda t, r: 1.0)
    _, breakdown = score(TENANT, LISTING)
    assert "behavior" in breakdown


def test_score_bounded() -> None:
    for rent in (1, 20000, 10**7):
        value, _ = score(TENANT, {**LISTING, "monthly_rent": rent})
        assert 0 <= value <= 100
