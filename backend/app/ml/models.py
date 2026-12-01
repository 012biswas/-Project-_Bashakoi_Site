"""Concrete ML models — stubs for I8."""

from __future__ import annotations

from typing import Any

from app.ml.base import MLModel


class RentRegressor(MLModel):
    kind = "rent_regression"

    def fit(self, X: Any, y: Any) -> None:
        raise NotImplementedError("I8: RentRegressor.fit")

    def predict(self, X: Any) -> Any:
        raise NotImplementedError("I8: RentRegressor.predict")


class AssessmentTree(MLModel):
    kind = "decision_tree"

    def fit(self, X: Any, y: Any) -> None:
        raise NotImplementedError("I8: AssessmentTree.fit")

    def predict(self, X: Any) -> Any:
        raise NotImplementedError("I8: AssessmentTree.predict")


class AssessmentSVM(MLModel):
    kind = "svm"

    def fit(self, X: Any, y: Any) -> None:
        raise NotImplementedError("I8: AssessmentSVM.fit")

    def predict(self, X: Any) -> Any:
        raise NotImplementedError("I8: AssessmentSVM.predict")


class AreaClusterer(MLModel):
    kind = "clustering"

    def fit(self, X: Any, y: Any = None) -> None:
        raise NotImplementedError("I8: AreaClusterer.fit")

    def predict(self, X: Any) -> Any:
        raise NotImplementedError("I8: AreaClusterer.predict")
