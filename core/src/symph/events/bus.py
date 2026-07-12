from __future__ import annotations

import asyncio
import logging

from symph.events.types import SymphEvent, EventHandler


_logger = logging.getLogger(__name__)


class IEventBus:
    async def publish(self, event: SymphEvent) -> None:
        ...

    def subscribe(self, event_type: str, handler: EventHandler) -> None:
        ...

    def unsubscribe(self, event_type: str, handler: EventHandler) -> None:
        ...

    async def get_history(self, limit: int = 100) -> list[SymphEvent]:
        return []


class EventBus(IEventBus):
    def __init__(self, history_size: int = 1000) -> None:
        self._history_size = history_size
        self._subscribers: dict[str, list[EventHandler]] = {}
        self._wildcard_subscribers: list[EventHandler] = []
        self._history: list[SymphEvent] = []
        self._lock = asyncio.Lock()

    async def publish(self, event: SymphEvent) -> None:
        async with self._lock:
            self._history.append(event)
            if len(self._history) > self._history_size:
                self._history.pop(0)
            handlers = list(self._subscribers.get(event.type, []))
            wildcards = list(self._wildcard_subscribers)

        for handler in handlers:
            try:
                await handler(event)
            except Exception:
                _logger.exception("Event handler failed for %s", event.type)

        for handler in wildcards:
            try:
                await handler(event)
            except Exception:
                _logger.exception("Wildcard handler failed for %s", event.type)

    def subscribe(self, event_type: str, handler: EventHandler) -> None:
        if event_type == "*":
            if handler not in self._wildcard_subscribers:
                self._wildcard_subscribers.append(handler)
            return
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        if handler not in self._subscribers[event_type]:
            self._subscribers[event_type].append(handler)

    def unsubscribe(self, event_type: str, handler: EventHandler) -> None:
        if event_type == "*":
            self._wildcard_subscribers = [
                h for h in self._wildcard_subscribers if h is not handler
            ]
            return
        if event_type in self._subscribers:
            self._subscribers[event_type] = [
                h for h in self._subscribers[event_type] if h is not handler
            ]

    async def get_history(self, limit: int = 100) -> list[SymphEvent]:
        async with self._lock:
            return list(self._history[-limit:])


class EventBusManager:
    def __init__(self) -> None:
        self._bus: EventBus | None = None

    def initialize(self, history_size: int = 1000) -> None:
        self._bus = EventBus(history_size=history_size)

    @property
    def bus(self) -> EventBus:
        if self._bus is None:
            msg = "EventBus not initialized"
            raise RuntimeError(msg)
        return self._bus

    async def close(self) -> None:
        if self._bus is not None:
            self._bus = None


event_bus_manager = EventBusManager()
