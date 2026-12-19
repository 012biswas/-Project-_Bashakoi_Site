"""Import a CSV of collected listings into data_collection_batches + unclaimed listings.

Usage: uv run python scripts/import_batch.py listings.csv --source "Prothom Alo" --method manual
Columns: title,monthly_rent,type_code,address_line,latitude,longitude,bedrooms,bathrooms
         [,area_name,size_sqft,furnishing,description,contact_phone,source_type,source_reference,source_url]
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from _boot import run

from app.modules.listings.importer import import_rows, parse_csv


async def main(db: Any, path: str, source: str, method: str) -> None:
    rows = parse_csv(Path(path).read_text(encoding="utf-8-sig"))
    result = await import_rows(db, rows, source, method)  # type: ignore[arg-type]
    print(result["imported"], "imported;", result["skipped"], "skipped")
    for err in result["errors"]:
        print("  row", err["row"], err["error"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--source", required=True)
    ap.add_argument("--method", default="manual")
    a = ap.parse_args()
    run(main, a.csv, a.source, a.method)
