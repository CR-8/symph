from __future__ import annotations


import pytest

from symph.events.types import SymphEvent, event, EVENT_TYPES, EVENT_CATEGORY_MAP
from symph.events.bus import EventBus


class TestSymphEvent:
    def test_default_fields(self) -> None:
        ev = SymphEvent(source="test", type="TestEvent")
        assert ev.source == "test"
        assert ev.type == "TestEvent"
        assert ev.data == {}
        assert ev.metadata is None
        assert ev.id is not None
        assert ev.timestamp is not None

    def test_custom_data(self) -> None:
        ev = SymphEvent(source="test", type="TestEvent", data={"key": "val"}, metadata={"trace": "abc"})
        assert ev.data["key"] == "val"
        assert ev.metadata == {"trace": "abc"}

    def test_event_constructor(self) -> None:
        ev = event("CustomEvent", source="svc", data={"a": 1})
        assert ev.type == "CustomEvent"
        assert ev.source == "svc"
        assert ev.data == {"a": 1}

    def test_event_type_constants(self) -> None:
        assert EVENT_TYPES.MediaItemAdded == "MediaItemAdded"
        assert EVENT_TYPES.PlaybackStarted == "PlaybackStarted"
        assert EVENT_TYPES.ServerStarted == "ServerStarted"

    def test_category_map(self) -> None:
        assert EVENT_CATEGORY_MAP[EVENT_TYPES.MediaItemAdded] == "media"
        assert EVENT_CATEGORY_MAP[EVENT_TYPES.UserLoggedIn] == "auth"
        assert EVENT_CATEGORY_MAP[EVENT_TYPES.ServerStarted] == "system"

    def test_event_serialization(self) -> None:
        ev = event("TestEvent", source="test", data={"x": 1})
        d = ev.model_dump()
        assert d["type"] == "TestEvent"
        assert d["data"]["x"] == 1
        restored = SymphEvent.model_validate(d)
        assert restored.type == ev.type
        assert restored.source == ev.source
        assert restored.data == ev.data


class TestEventBus:
    @pytest.fixture
    def bus(self) -> EventBus:
        return EventBus(history_size=10)

    async def test_publish_and_subscribe(self, bus: EventBus) -> None:
        received: list[SymphEvent] = []

        async def handler(ev: SymphEvent) -> None:
            received.append(ev)

        bus.subscribe("TestEvent", handler)
        ev = event("TestEvent", source="test")
        await bus.publish(ev)
        assert len(received) == 1
        assert received[0].type == "TestEvent"
        assert received[0].id == ev.id

    async def test_multiple_subscribers(self, bus: EventBus) -> None:
        r1: list[SymphEvent] = []
        r2: list[SymphEvent] = []

        async def h1(ev: SymphEvent) -> None:
            r1.append(ev)

        async def h2(ev: SymphEvent) -> None:
            r2.append(ev)

        bus.subscribe("TestEvent", h1)
        bus.subscribe("TestEvent", h2)
        await bus.publish(event("TestEvent", source="test"))
        assert len(r1) == 1
        assert len(r2) == 1

    async def test_unsubscribe(self, bus: EventBus) -> None:
        received: list[SymphEvent] = []

        async def handler(ev: SymphEvent) -> None:
            received.append(ev)

        bus.subscribe("TestEvent", handler)
        await bus.publish(event("TestEvent", source="test"))
        assert len(received) == 1

        bus.unsubscribe("TestEvent", handler)
        await bus.publish(event("TestEvent", source="test"))
        assert len(received) == 1

    async def test_no_handler_for_type(self, bus: EventBus) -> None:
        bus.subscribe("TypeA", lambda ev: None)
        await bus.publish(event("TypeB", source="test"))

    async def test_wildcard_subscriber(self, bus: EventBus) -> None:
        received: list[SymphEvent] = []

        async def handler(ev: SymphEvent) -> None:
            received.append(ev)

        bus.subscribe("*", handler)
        await bus.publish(event("Event1", source="test"))
        await bus.publish(event("Event2", source="test"))
        assert len(received) == 2

    async def test_wildcard_unsubscribe(self, bus: EventBus) -> None:
        received: list[SymphEvent] = []

        async def handler(ev: SymphEvent) -> None:
            received.append(ev)

        bus.subscribe("*", handler)
        bus.unsubscribe("*", handler)
        await bus.publish(event("Test", source="test"))
        assert len(received) == 0

    async def test_handler_exception_doesnt_bubble(self, bus: EventBus) -> None:
        async def bad_handler(ev: SymphEvent) -> None:
            raise ValueError("boom")

        good: list[SymphEvent] = []

        async def good_handler(ev: SymphEvent) -> None:
            good.append(ev)

        bus.subscribe("TestEvent", bad_handler)
        bus.subscribe("TestEvent", good_handler)
        await bus.publish(event("TestEvent", source="test"))
        assert len(good) == 1

    async def test_history(self, bus: EventBus) -> None:
        for i in range(5):
            await bus.publish(event(f"Event{i}", source="test"))
        history = await bus.get_history()
        assert len(history) == 5

    async def test_history_limit(self, bus: EventBus) -> None:
        for i in range(20):
            await bus.publish(event(f"Event{i}", source="test"))
        history = await bus.get_history(limit=5)
        assert len(history) == 5

    async def test_history_respects_max_size(self, bus: EventBus) -> None:
        for i in range(15):
            await bus.publish(event(f"Event{i}", source="test"))
        history = await bus.get_history(limit=100)
        assert len(history) == 10

    async def test_duplicate_subscribe_noop(self, bus: EventBus) -> None:
        received: list[SymphEvent] = []

        async def handler(ev: SymphEvent) -> None:
            received.append(ev)

        bus.subscribe("Test", handler)
        bus.subscribe("Test", handler)
        await bus.publish(event("Test", source="test"))
        assert len(received) == 1
