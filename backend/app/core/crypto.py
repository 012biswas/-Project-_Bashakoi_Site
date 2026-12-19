"""AES-256-GCM chat encryption (encryption at rest with server-held keys, not end-to-end)."""

from __future__ import annotations

import base64
import json
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import settings

LEGACY_PLAINTEXT_VERSION = 0  # rows written before encryption was wired (I2–I6 slice)


def _keys() -> dict[int, bytes]:
    raw = json.loads(settings.chat_keys or "{}")
    return {int(v): base64.b64decode(k) for v, k in raw.items() if k}


def encrypt(plaintext: str, key_version: int | None = None) -> tuple[bytes, bytes, int]:
    """Return (ciphertext, nonce, key_version)."""
    version = key_version if key_version is not None else settings.chat_active_key_version
    key = _keys().get(version)
    if key is None:
        raise RuntimeError(f"chat key version {version} is not configured")
    nonce = os.urandom(12)
    return AESGCM(key).encrypt(nonce, plaintext.encode("utf-8"), None), nonce, version


def decrypt(ciphertext: bytes, nonce: bytes, key_version: int) -> str:
    if key_version == LEGACY_PLAINTEXT_VERSION:
        return bytes(ciphertext).decode("utf-8", errors="replace")
    key = _keys().get(key_version)
    if key is None:
        return "[message unavailable]"
    return AESGCM(key).decrypt(bytes(nonce), bytes(ciphertext), None).decode("utf-8")
