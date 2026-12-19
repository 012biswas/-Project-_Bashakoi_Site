import base64
import json

import pytest

from app.core import crypto
from app.core.config import settings


def _keys(**versions: bytes) -> str:
    return json.dumps(
        {v.removeprefix("v"): base64.b64encode(k).decode() for v, k in versions.items()}
    )


@pytest.fixture
def two_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "chat_keys", _keys(v1=b"a" * 32, v2=b"b" * 32))
    monkeypatch.setattr(settings, "chat_active_key_version", 1)


def test_roundtrip_and_ciphertext_differs(two_keys: None) -> None:
    cipher, nonce, version = crypto.encrypt("hello বাংলা")
    assert version == 1 and b"hello" not in cipher and len(nonce) == 12
    assert crypto.decrypt(cipher, nonce, version) == "hello বাংলা"


def test_nonce_is_random(two_keys: None) -> None:
    assert crypto.encrypt("x")[1] != crypto.encrypt("x")[1]


def test_key_rotation_old_messages_still_readable(
    two_keys: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    old = crypto.encrypt("from v1")
    monkeypatch.setattr(settings, "chat_active_key_version", 2)
    new = crypto.encrypt("from v2")
    assert new[2] == 2
    assert crypto.decrypt(*old) == "from v1"
    assert crypto.decrypt(*new) == "from v2"


def test_tampering_is_detected(two_keys: None) -> None:
    cipher, nonce, version = crypto.encrypt("secret")
    bad = bytes([cipher[0] ^ 1]) + cipher[1:]
    with pytest.raises(Exception):  # noqa: B017 - cryptography InvalidTag
        crypto.decrypt(bad, nonce, version)


def test_legacy_plaintext_rows_are_readable() -> None:
    assert crypto.decrypt(b"old", b"", 0) == "old"


def test_missing_key_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "chat_keys", "{}")
    with pytest.raises(RuntimeError):
        crypto.encrypt("x")
