import pytest
from pydantic import ValidationError

from app.modules.ratings.schemas import ReportCreate
from app.modules.ratings.service import best_evidence


def ev(level: str, kind: str = "conversation") -> dict:
    return {"level": level, "kind": kind, "evidence_id": level, "property_id": None}


def test_highest_level_wins() -> None:
    picked = best_evidence(
        [ev("chat_only"), ev("settled_tenant", "tenancy"), ev("booked", "booking")]
    )
    assert picked["level"] == "settled_tenant"


def test_none_when_empty() -> None:
    assert best_evidence([]) is None


def test_report_requires_exactly_one_target() -> None:
    with pytest.raises(ValidationError):
        ReportCreate(report_type="other")
    with pytest.raises(ValidationError):
        ReportCreate(
            report_type="other",
            target_user_id="3f2504e0-4f89-11d3-9a0c-0305e82c3301",
            target_listing_id="3f2504e0-4f89-11d3-9a0c-0305e82c3302",
        )
