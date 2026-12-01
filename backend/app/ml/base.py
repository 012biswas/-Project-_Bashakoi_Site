from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class MLModel(ABC):
    kind: str

    @abstractmethod
    def fit(self, X: Any, y: Any) -> None: ...

    @abstractmethod
    def predict(self, X: Any) -> Any: ...

    def save(self) -> bytes:
        raise NotImplementedError("I8: MLModel.save")

    @classmethod
    def load(cls, blob: bytes) -> MLModel:
        raise NotImplementedError("I8: MLModel.load")
