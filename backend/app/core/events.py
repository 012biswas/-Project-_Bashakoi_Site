from __future__ import annotations

import logging
from collections import defaultdict
from collections.abc import Awaitable, Callable
from typing import Any

log = logging.getLogger("bashakoi.events")

Observer = Callable[[dict[str, Any]], Awaitable[None]]

CHAT_PREFIX = "chat:"
CHAT_MESSAGE = "chat.message"
INQUIRY_CREATED = "inquiry.created"
INQUIRY_RESPONDED = "inquiry.responded"
LISTING_PUBLISHED = "listing.published"
LISTING_STATE_CHANGED = "listing.state_changed"
RATING_CREATED = "rating.created"
BOOKING_CHANGED = "booking.changed"
REPORT_CREATED = "report.created"
PREFERENCES_CHANGED = "preferences.changed"


def chat_topic(conversation_id: Any) -> str:
    return f"{CHAT_PREFIX}{conversation_id}"


class EventBus:
    """In-process observer bus. Single-process only; swap for LISTEN/NOTIFY to scale out."""

    def __init__(self) -> None:
        self._observers: dict[str, list[Observer]] = defaultdict(list)

    def subscribe(self, topic: str, fn: Observer) -> Callable[[], None]:
        self._observers[topic].append(fn)

        def unsubscribe() -> None:
            self._observers[topic] = [o for o in self._observers[topic] if o is not fn]

        return unsubscribe

    async def publish(self, topic: str, payload: dict[str, Any]) -> None:
        for fn in list(self._observers.get(topic, [])):
            try:
                await fn(payload)
            except Exception:
                log.exception("observer failed for topic %s", topic)

    def clear(self) -> None:
        self._observers.clear()


bus = EventBus()
