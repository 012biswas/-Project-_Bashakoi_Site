"""Short-lived WebSocket tickets and the live-socket registry (single process)."""

from __future__ import annotations

import secrets
import time
from collections import Counter
from uuid import UUID

TICKET_TTL = 30
_tickets: dict[str, tuple[float, UUID, UUID]] = {}
_live: Counter[tuple[UUID, UUID]] = Counter()


def issue_ticket(user_id: UUID, conversation_id: UUID) -> str:
    now = time.monotonic()
    for key in [k for k, v in _tickets.items() if v[0] < now]:
        _tickets.pop(key, None)
    ticket = secrets.token_urlsafe(24)
    _tickets[ticket] = (now + TICKET_TTL, user_id, conversation_id)
    return ticket


def redeem_ticket(ticket: str) -> tuple[UUID, UUID] | None:
    """Single use: a ticket is removed the first time it is presented."""
    entry = _tickets.pop(ticket, None)
    if entry is None or entry[0] < time.monotonic():
        return None
    return entry[1], entry[2]


def connected(conversation_id: UUID, user_id: UUID) -> None:
    _live[(conversation_id, user_id)] += 1


def disconnected(conversation_id: UUID, user_id: UUID) -> None:
    key = (conversation_id, user_id)
    _live[key] -= 1
    if _live[key] <= 0:
        del _live[key]


def has_live_socket(conversation_id: UUID, user_id: UUID) -> bool:
    return _live.get((conversation_id, user_id), 0) > 0
