"""Shared FeaturePipeline (sklearn ColumnTransformer). Implemented in I8."""

from __future__ import annotations

from typing import Any


class FeaturePipeline:
    def fit(self, rows: list[dict[str, Any]]) -> FeaturePipeline:
        raise NotImplementedError("I8: FeaturePipeline.fit")

    def transform(self, rows: list[dict[str, Any]]) -> Any:
        raise NotImplementedError("I8: FeaturePipeline.transform")
