"""Bulk import of collected (unclaimed) listings. Shared by the CLI script and the admin API."""

from __future__ import annotations

import csv
import io
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError

from app.modules.listings import repo
from app.supabase_handler.handler import SupabaseHandler

SourceType = Literal[
    "provider_submitted", "newspaper", "signboard", "website", "social_media", "other"
]
Method = Literal["provider_upload", "manual", "scraping", "ocr", "api_import"]
Furnishing = Literal["unfurnished", "semi_furnished", "furnished"]


class ImportRow(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    monthly_rent: float = Field(gt=0)
    type_code: str
    address_line: str = Field(min_length=3)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    bedrooms: int = Field(ge=0, le=20)
    bathrooms: int = Field(ge=0, le=20)
    area_name: str | None = None
    size_sqft: int | None = Field(default=None, gt=0)
    furnishing: Furnishing = "unfurnished"
    description: str | None = None
    contact_phone: str | None = None
    source_type: SourceType = "other"
    source_reference: str | None = None
    source_url: str | None = None


def parse_csv(text: str) -> list[dict[str, Any]]:
    """Read CSV text into dicts, turning empty cells into None."""
    reader = csv.DictReader(io.StringIO(text))
    return [{k.strip(): (v.strip() or None) for k, v in row.items() if k} for row in reader]


async def import_rows(
    db: SupabaseHandler,
    rows: list[dict[str, Any]],
    source_name: str,
    method: Method = "manual",
    notes: str | None = None,
) -> dict[str, Any]:
    """Insert valid rows as published, unclaimed listings; report invalid rows by number."""
    errors: list[dict[str, Any]] = []
    imported = 0
    types = {
        r["code"]: r["type_id"] for r in await db.fetch("select code, type_id from property_types")
    }
    areas = {
        r["name"].lower(): r["area_id"] for r in await db.fetch("select area_id, name from areas")
    }
    async with db.tx() as conn:
        batch_id = await conn.fetchval(
            "insert into data_collection_batches (source_name, collection_method, notes) "
            "values ($1, $2, $3) returning batch_id",
            source_name,
            method,
            notes,
        )
        for n, raw in enumerate(rows, start=1):
            try:
                row = ImportRow.model_validate(raw)
                if row.type_code not in types:
                    raise ValueError(f"unknown type_code {row.type_code}")
                async with conn.transaction():
                    await _insert_one(conn, row, types, areas, batch_id)
                imported += 1
            except (ValidationError, ValueError) as exc:
                errors.append({"row": n, "error": str(exc).splitlines()[0][:200]})
            except Exception as exc:
                errors.append({"row": n, "error": f"database rejected row: {exc}"[:200]})
        await conn.execute(
            "update data_collection_batches set listings_collected = $2 where batch_id = $1",
            batch_id,
            imported,
        )
    return {
        "batch_id": batch_id,
        "imported": imported,
        "skipped": len(errors),
        "errors": errors[:50],
    }


async def _insert_one(
    conn: Any, row: ImportRow, types: dict[str, int], areas: dict[str, int], batch_id: int
) -> None:
    area_id = areas.get((row.area_name or "").lower()) or await repo.assign_area(
        conn, row.latitude, row.longitude
    )
    prop_id = await conn.fetchval(
        """
        insert into properties (host_id, type_id, area_id, address_line, location, size_sqft,
                                bedrooms, bathrooms, furnishing)
        values (null, $1, $2, $3, ST_SetSRID(ST_MakePoint($4, $5), 4326)::geography,
                $6, $7, $8, $9)
        returning property_id
        """,
        types[row.type_code],
        area_id,
        row.address_line,
        row.longitude,
        row.latitude,
        row.size_sqft,
        row.bedrooms,
        row.bathrooms,
        row.furnishing,
    )
    listing_id = await conn.fetchval(
        """
        insert into listings (property_id, title, description, monthly_rent, contact_phone,
                              source_type, source_url, source_reference, batch_id)
        values ($1, $2, $3, $4, $5, $6, $7, $8, $9) returning listing_id
        """,
        prop_id,
        row.title,
        row.description,
        row.monthly_rent,
        row.contact_phone,
        row.source_type,
        row.source_url,
        row.source_reference,
        batch_id,
    )
    await conn.execute("insert into listing_restrictions (listing_id) values ($1)", listing_id)
    await conn.execute("insert into available_listings (listing_id) values ($1)", listing_id)
    await repo.recompute_landmarks(conn, prop_id)
