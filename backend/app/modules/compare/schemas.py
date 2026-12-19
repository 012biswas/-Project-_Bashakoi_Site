"""Pydantic schemas for the comparator."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

Kind = Literal["listing", "host", "tenant"]


class CompareRequest(BaseModel):
    kind: Kind
    ids: list[UUID] = Field(min_length=2, max_length=4)


class CompareColumn(BaseModel):
    id: UUID
    title: str
    photo: str | None = None


class CompareRow(BaseModel):
    key: str
    label: str
    values: list[Any]
    best_index: int | None = None


class CompareResponse(BaseModel):
    kind: Kind
    columns: list[CompareColumn]
    rows: list[CompareRow]


class ComparisonCreate(BaseModel):
    name: str | None = Field(default=None, max_length=80)
    kind: Kind
    ids: list[UUID] = Field(min_length=2, max_length=4)


class ComparisonSet(BaseModel):
    comparison_id: UUID
    name: str | None = None
    kind: Kind
    ids: list[UUID]
    created_at: datetime
