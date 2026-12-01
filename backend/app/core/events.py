from __future__ import annotations

from collections import defaultdict
from collections.abc import Awaitable, Callable
from typing import Any

Observer = Callable[[dict[str, Any]], Awaitable[None]]

# Topic constants (observers register in I1+)
CHAT_PREFIX = "chat:"
INQUIRY_CREATED = "inquiry.created"
INQUIRY_RESPONDED = "inquiry.responded"
LISTING_PUBLISHED = "listing.published"
LISTING_STATE_CHANGED = "listing.state_changed"
RATING_CREATED = "rating.created"
BOOKING_CHANGED = "booking.changed"
REPORT_CREATED = "report.created"
PREFERENCES_CHANGED = "preferences.changed"


class EventBus:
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
                # One failing observer must not break others (I0 stub behaviour).
                continue


bus = EventBus()
