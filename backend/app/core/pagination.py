from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class PageParams(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=50)


class Page(BaseModel, Generic[T]):  # noqa: UP046 — PEP 695 syntax needs Python 3.12
    items: list[T]
    total: int
    page: int
    page_size: int
