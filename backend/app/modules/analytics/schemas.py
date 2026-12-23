"""Pydantic schemas for rental analytics."""

from datetime import date
from typing import Literal

from pydantic import BaseModel

AreaMetric = Literal["avg_rent", "median_rent", "listing_count", "avg_rent_per_sqft"]


class CitySummary(BaseModel):
    active_listings: int
    areas_with_listings: int
    avg_rent: float | None = None
    median_rent: float | None = None
    min_rent: float | None = None
    max_rent: float | None = None
    avg_rent_per_sqft: float | None = None
    type_distribution: dict[str, int] = {}


class AreaStat(BaseModel):
    area_id: int
    name: str
    name_bn: str | None = None
    snapshot_date: date
    listing_count: int
    avg_rent: float | None = None
    median_rent: float | None = None
    p25_rent: float | None = None
    p75_rent: float | None = None
    min_rent: float | None = None
    max_rent: float | None = None
    avg_size_sqft: float | None = None
    avg_rent_per_sqft: float | None = None
    property_type_distribution: dict[str, int] = {}
    rank: int | None = None


class AreaPoint(BaseModel):
    snapshot_date: date
    listing_count: int
    avg_rent: float | None = None
    median_rent: float | None = None


class PriceBand(BaseModel):
    label: str
    min_rent: float
    max_rent: float | None = None
    count: int


class AreaDetail(BaseModel):
    stat: AreaStat | None = None
    history: list[AreaPoint] = []
    price_bands: list[PriceBand] = []
