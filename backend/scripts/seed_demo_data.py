"""Generate ~500 SYNTHETIC Dhaka listings for development. Not real market data.

Usage: uv run python scripts/seed_demo_data.py [--count 500]
Run seed_reference.py first so areas have centroids. Rent depends on area, size and bedrooms.
"""

from __future__ import annotations

import argparse
import random
from typing import Any

from _boot import run
from seed_reference import AREA_CENTROIDS  # type: ignore[import-not-found]

from app.modules.listings.importer import import_rows

# Relative price level per area (1.0 = city average)
AREA_LEVEL = {
    "Gulshan": 1.9,
    "Banani": 1.8,
    "Dhanmondi": 1.4,
    "Uttara": 1.1,
    "Bashundhara": 1.2,
    "Lalmatia": 1.2,
    "Mohakhali": 1.3,
    "Mirpur": 0.8,
    "Mohammadpur": 0.9,
    "Badda": 0.85,
    "Motijheel": 1.0,
    "Farmgate": 1.0,
    "Malibagh": 0.9,
    "Rampura": 0.85,
    "Khilgaon": 0.8,
}
TYPES = [
    ("flat_apartment", 0.7),
    ("house", 0.05),
    ("room", 0.12),
    ("sublet", 0.06),
    ("studio", 0.07),
]


def make_row(rng: random.Random, i: int) -> dict[str, Any]:
    area = rng.choice(list(AREA_CENTROIDS))
    lat, lng = AREA_CENTROIDS[area]
    type_code = rng.choices([t for t, _ in TYPES], [w for _, w in TYPES])[0]
    beds = 1 if type_code in ("room", "studio") else rng.choice([1, 2, 2, 3, 3, 4])
    size = int(250 + beds * rng.uniform(220, 380))
    rent = round((9000 + size * 9 + beds * 2500) * AREA_LEVEL[area] * rng.uniform(0.85, 1.2), -2)
    return {
        "title": f"{beds}-bed {type_code.replace('_', ' ')} in {area} #{i}",
        "monthly_rent": rent,
        "type_code": type_code,
        "address_line": f"Road {rng.randint(1, 30)}, House {rng.randint(1, 90)}, {area}",
        "latitude": lat + rng.uniform(-0.008, 0.008),
        "longitude": lng + rng.uniform(-0.008, 0.008),
        "bedrooms": beds,
        "bathrooms": max(1, beds - rng.choice([0, 0, 1])),
        "area_name": area,
        "size_sqft": size,
        "furnishing": rng.choice(["unfurnished", "semi_furnished", "furnished"]),
        "description": "Synthetic demo listing generated for development.",
        "source_type": rng.choice(["newspaper", "signboard", "website"]),
        "source_reference": "synthetic demo data",
    }


async def main(db: Any, count: int) -> None:
    rng = random.Random(42)
    rows = [make_row(rng, i) for i in range(1, count + 1)]
    result = await import_rows(
        db, rows, "synthetic-demo", "manual", "Synthetic data for development"
    )
    print(result["imported"], "listings imported;", result["skipped"], "skipped")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=500)
    run(main, ap.parse_args().count)
