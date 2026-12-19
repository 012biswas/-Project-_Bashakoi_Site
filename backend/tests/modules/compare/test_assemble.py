from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.modules.compare.schemas import CompareRequest
from app.modules.compare.service import LISTING_ROWS, assemble, best_index


def test_best_index_rules() -> None:
    assert best_index([30000, 20000, 25000], "min") == 1  # lowest rent wins
    assert best_index([800, 1200, 900], "max") == 1  # biggest size wins
    assert best_index([1, 1], "max") is None  # tie
    assert best_index(["a", "b"], None) is None
    assert best_index([None, 5], "min") is None  # needs two numbers
    assert best_index([None, 5, 3], "min") == 2


def test_assemble_skips_empty_rows_and_marks_best() -> None:
    a, b = uuid4(), uuid4()
    rows = {
        a: {"monthly_rent": 20000, "size_sqft": 900},
        b: {"monthly_rent": 18000, "size_sqft": 1000},
    }
    out = {r.key: r for r in assemble([a, b], rows, LISTING_ROWS)}
    assert out["monthly_rent"].best_index == 1
    assert out["size_sqft"].best_index == 1
    assert "security_deposit" not in out  # nobody has a value


def test_request_enforces_two_to_four_ids() -> None:
    ids = [uuid4() for _ in range(5)]
    with pytest.raises(ValidationError):
        CompareRequest(kind="listing", ids=ids[:1])
    with pytest.raises(ValidationError):
        CompareRequest(kind="listing", ids=ids)
    assert CompareRequest(kind="host", ids=ids[:4])
