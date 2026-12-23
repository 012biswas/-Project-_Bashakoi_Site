"""Write the OpenAPI schema to a file without starting a server or touching the database.

Usage: uv run python scripts/dump_openapi.py ../frontend/openapi.json
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
for key, value in {
    "DATABASE_URL": "",
    "SUPABASE_URL": "",
    "SUPABASE_SECRET_KEY": "",
    "CORS_ORIGINS": '["http://localhost:5173"]',
}.items():
    os.environ.setdefault(key, value)

from app.main import create_app  # noqa: E402

out = Path(sys.argv[1] if len(sys.argv) > 1 else "openapi.json")
PREFIX = "/api/v1"  # the frontend client uses it as baseUrl, so generated paths omit it
spec = create_app().openapi()
spec["paths"] = {
    (path[len(PREFIX) :] if path.startswith(PREFIX) else path): item
    for path, item in spec["paths"].items()
}
out.write_text(json.dumps(spec, indent=2), encoding="utf-8")
print("wrote", out)
