"""Seed reference data: EULA v1, area centroids, optional landmarks CSV and areas GeoJSON.

Usage: uv run python scripts/seed_reference.py [--landmarks landmarks.csv] [--areas areas.geojson]
Idempotent. Landmarks CSV columns: name,landmark_type,latitude,longitude[,name_bn]
GeoJSON features need properties.name and a (Multi)Polygon geometry.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

from _boot import run

# Approximate neighbourhood centres (lat, lng) for the starter areas in the schema.
AREA_CENTROIDS = {
    "Mirpur": (23.8223, 90.3654),
    "Dhanmondi": (23.7461, 90.3742),
    "Gulshan": (23.7925, 90.4078),
    "Banani": (23.7937, 90.4066),
    "Uttara": (23.8759, 90.3795),
    "Mohammadpur": (23.7662, 90.3586),
    "Badda": (23.7806, 90.4258),
    "Bashundhara": (23.8196, 90.4310),
    "Motijheel": (23.7330, 90.4172),
    "Farmgate": (23.7561, 90.3872),
    "Malibagh": (23.7497, 90.4125),
    "Rampura": (23.7612, 90.4247),
    "Mohakhali": (23.7782, 90.4046),
    "Khilgaon": (23.7506, 90.4296),
    "Lalmatia": (23.7547, 90.3689),
}


async def main(db: Any, landmarks: str | None, areas: str | None) -> None:
    await db.execute(
        "insert into eula_versions (version, effective_from, document_url) "
        "values ('v1', now() - interval '1 minute', '/docs/eula-v1') on conflict do nothing"
    )
    for name, (lat, lng) in AREA_CENTROIDS.items():
        await db.execute(
            "update areas set centroid = ST_SetSRID(ST_MakePoint($2, $3), 4326)::geography "
            "where name = $1 and centroid is null",
            name,
            lng,
            lat,
        )
    if areas:
        await load_areas(db, Path(areas))
    if landmarks:
        await load_landmarks(db, Path(landmarks))
    print("reference data seeded")


async def load_areas(db: Any, path: Path) -> None:
    for feat in json.loads(path.read_text(encoding="utf-8"))["features"]:
        geom = json.dumps(feat["geometry"])
        await db.execute(
            """
            update areas set boundary = ST_Multi(ST_SetSRID(ST_GeomFromGeoJSON($2), 4326)),
                             centroid = coalesce(centroid,
                               ST_Centroid(ST_SetSRID(ST_GeomFromGeoJSON($2), 4326))::geography)
            where name = $1
            """,
            feat["properties"]["name"],
            geom,
        )


async def load_landmarks(db: Any, path: Path) -> None:
    with path.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            await db.execute(
                "insert into landmarks (name, name_bn, landmark_type, location) "
                "select $1, $2, $3::landmark_type, "
                "ST_SetSRID(ST_MakePoint($4, $5), 4326)::geography "
                "where not exists (select 1 from landmarks where name = $1)",
                row["name"],
                row.get("name_bn") or None,
                row.get("landmark_type") or "other",
                float(row["longitude"]),
                float(row["latitude"]),
            )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--landmarks")
    ap.add_argument("--areas")
    a = ap.parse_args()
    run(main, a.landmarks, a.areas)
