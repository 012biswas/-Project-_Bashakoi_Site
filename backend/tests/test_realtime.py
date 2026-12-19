import time
from uuid import uuid4

from app.core.events import EventBus
from app.modules.chat import realtime


def test_ticket_is_single_use_and_expires(monkeypatch) -> None:
    uid, cid = uuid4(), uuid4()
    t = realtime.issue_ticket(uid, cid)
    assert realtime.redeem_ticket(t) == (uid, cid)
    assert realtime.redeem_ticket(t) is None
    t2 = realtime.issue_ticket(uid, cid)
    real = time.monotonic
    monkeypatch.setattr(time, "monotonic", lambda: real() + 60)
    assert realtime.redeem_ticket(t2) is None


def test_live_socket_registry() -> None:
    uid, cid = uuid4(), uuid4()
    assert not realtime.has_live_socket(cid, uid)
    realtime.connected(cid, uid)
    assert realtime.has_live_socket(cid, uid)
    realtime.disconnected(cid, uid)
    assert not realtime.has_live_socket(cid, uid)


async def test_event_bus_isolates_failing_observer() -> None:
    bus, seen = EventBus(), []

    async def bad(_p: dict) -> None:
        raise RuntimeError("boom")

    async def good(p: dict) -> None:
        seen.append(p["x"])

    bus.subscribe("t", bad)
    unsub = bus.subscribe("t", good)
    await bus.publish("t", {"x": 1})
    unsub()
    await bus.publish("t", {"x": 2})
    assert seen == [1]
