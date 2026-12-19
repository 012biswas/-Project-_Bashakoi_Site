"""Pydantic schemas for the map endpoints."""

from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel


class Marker(BaseModel):
    listing_id: UUID
    latitude: float
    longitude: float
    monthly_rent: float
    host_rating: float | None = None
    property_type: str | None = None


class MarkersResponse(BaseModel):
    markers: list[Marker]
    truncated: bool = False


class Feature(BaseModel):
    type: Literal["Feature"] = "Feature"
    geometry: dict[str, Any] | None = None
    properties: dict[str, Any]


class FeatureCollection(BaseModel):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[Feature]


class HeatPoint(BaseModel):
    lat: float
    lng: float
    weight: float
