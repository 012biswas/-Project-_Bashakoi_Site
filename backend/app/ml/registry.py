"""kind → class registry; load active model. Implemented in I8."""

from __future__ import annotations

from typing import Any

from app.ml.base import MLModel
from app.ml.models import AreaClusterer, AssessmentSVM, AssessmentTree, RentRegressor

REGISTRY: dict[str, type[MLModel]] = {
    "rent_regression": RentRegressor,
    "decision_tree": AssessmentTree,
    "svm": AssessmentSVM,
    "clustering": AreaClusterer,
}


def get_active(kind: str) -> MLModel | None:
    raise NotImplementedError("I8: load active model from ml_models + Storage")


def cache_clear() -> None:
    return None
