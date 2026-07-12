from __future__ import annotations

import pytest

from symph.config.settings import SymphConfig, DatabaseConfig
from symph.database.session import db_manager
from symph.events.bus import EventBus
from symph.events.persistent_bus import PersistentEventBus
from symph.events.types import event


@pytest.fixture
async def persistent_bus():
    cfg = SymphConfig(database=DatabaseConfig(url="sqlite+aiosqlite://"))
    db_manager.initialize(cfg)
    await db_manager.create_all()
    bus = PersistentEventBus(EventBus(history_size=10))
    yield bus
    await db_manager.close()


class TestPersistentEventBus:
    async def test_publish_persists_to_db(self, persistent_bus: PersistentEventBus) -> None:
        await persistent_bus.publish(event("TestEvent", source="test", data={"key": "val"}))
        history = await persistent_bus.get_history()
        assert len(history) == 1
        assert history[0].type == "TestEvent"
        assert history[0].source == "test"
        assert history[0].data == {"key": "val"}

    async def test_publish_multiple_events(self, persistent_bus: PersistentEventBus) -> None:
        await persistent_bus.publish(event("EventA", source="src1"))
        await persistent_bus.publish(event("EventB", source="src2"))
        history = await persistent_bus.get_history()
        assert len(history) == 2

    async def test_get_history_deduplicates(self, persistent_bus: PersistentEventBus) -> None:
        ev = event("DedupEvent", source="test")
        await persistent_bus.publish(ev)
        history = await persistent_bus.get_history()
        assert len(history) == 1
        assert history[0].id == ev.id

    async def test_history_limit(self, persistent_bus: PersistentEventBus) -> None:
        for i in range(5):
            await persistent_bus.publish(event(f"Event{i}", source="test"))
        history = await persistent_bus.get_history(limit=2)
        assert len(history) == 2

    async def test_subscribe_delegates(self, persistent_bus: PersistentEventBus) -> None:
        received = []

        async def handler(ev):
            received.append(ev)

        persistent_bus.subscribe("TestEvent", handler)
        await persistent_bus.publish(event("TestEvent", source="test"))
        assert len(received) == 1

    async def test_unsubscribe_delegates(self, persistent_bus: PersistentEventBus) -> None:
        received = []

        async def handler(ev):
            received.append(ev)

        persistent_bus.subscribe("TestEvent", handler)
        persistent_bus.unsubscribe("TestEvent", handler)
        await persistent_bus.publish(event("TestEvent", source="test"))
        assert len(received) == 0

    async def test_replay_events(self, persistent_bus: PersistentEventBus) -> None:
        await persistent_bus.publish(event("ReplayEvent", source="test", data={"n": 1}))
        received = []

        async def handler(ev):
            received.append(ev)

        persistent_bus.subscribe("ReplayEvent", handler)
        await persistent_bus.replay_events()
        assert len(received) == 1
        assert received[0].data == {"n": 1}
