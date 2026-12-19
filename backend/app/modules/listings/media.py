"""Image validation and normalisation (Pillow): sniff type, strip EXIF/GPS, bound dimensions."""

from __future__ import annotations

import asyncio
import io

from PIL import Image, UnidentifiedImageError

from app.core.errors import Unprocessable

MAX_SIDE = 1600
_FORMATS = {
    "JPEG": ("image/jpeg", "jpg"),
    "PNG": ("image/png", "png"),
    "WEBP": ("image/webp", "webp"),
}


def _process(data: bytes) -> tuple[bytes, str, str]:
    try:
        probe = Image.open(io.BytesIO(data))
        probe.verify()
        img = Image.open(io.BytesIO(data))
        fmt = img.format or ""
        if fmt not in _FORMATS:
            raise Unprocessable("media.invalid_type", "Only JPEG, PNG, or WebP images are allowed")
        img.load()
    except (UnidentifiedImageError, OSError, SyntaxError) as exc:
        raise Unprocessable("media.invalid_image", "That file is not a valid image") from exc

    if img.mode == "P":
        img = img.convert("RGBA")
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    # Re-encode pixel data only: drops EXIF (including GPS) and any appended payload.
    clean = Image.new(img.mode, img.size)
    clean.putdata(list(img.getdata()))
    if fmt == "JPEG" and clean.mode not in ("RGB", "L"):
        clean = clean.convert("RGB")
    out = io.BytesIO()
    clean.save(out, format=fmt, quality=85)
    mime, ext = _FORMATS[fmt]
    return out.getvalue(), mime, ext


async def normalise_image(data: bytes, max_bytes: int) -> tuple[bytes, str, str]:
    """Return (clean_bytes, mime, extension) or raise a 422."""
    if not data or len(data) > max_bytes:
        raise Unprocessable("media.invalid_size", "Image must be under 5 MB")
    return await asyncio.to_thread(_process, data)
