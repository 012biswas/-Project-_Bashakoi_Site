from types import SimpleNamespace

import pytest

from app.supabase_handler import handler as handler_mod


async def test_sign_in_uses_ephemeral_client_not_shared(monkeypatch: pytest.MonkeyPatch) -> None:
    shared_called = False

    class SharedAuth:
        def sign_in_with_password(self, _creds: dict) -> None:
            nonlocal shared_called
            shared_called = True

    class EphemeralAuth:
        def sign_in_with_password(self, creds: dict) -> SimpleNamespace:
            return SimpleNamespace(
                session=SimpleNamespace(access_token="tok-123", refresh_token="ref-1"),
                user=SimpleNamespace(id="user-1", email=creds["email"]),
            )

    monkeypatch.setattr(
        handler_mod, "_new_supabase_client", lambda: SimpleNamespace(auth=EphemeralAuth())
    )

    gw = handler_mod.AuthGateway()
    gw.bind(SimpleNamespace(auth=SharedAuth()))

    result = await gw.sign_in("a@b.com", "secret123")
    assert result == {
        "access_token": "tok-123",
        "refresh_token": "ref-1",
        "user_id": "user-1",
        "email": "a@b.com",
    }
    assert shared_called is False
