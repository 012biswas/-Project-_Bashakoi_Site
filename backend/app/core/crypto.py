"""AES-256-GCM chat encryption. Implemented in I6."""

from __future__ import annotations


def encrypt(plaintext: str, key_version: int | None = None) -> tuple[bytes, bytes, int]:
    """Return (ciphertext, nonce, key_version)."""
    raise NotImplementedError("I6: AES-GCM encrypt")


def decrypt(ciphertext: bytes, nonce: bytes, key_version: int) -> str:
    raise NotImplementedError("I6: AES-GCM decrypt")
