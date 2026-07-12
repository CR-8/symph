from __future__ import annotations

import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from symph.events.bus import event_bus_manager
from symph.events.types import SymphEvent

_logger = logging.getLogger(__name__)

router = APIRouter(tags=["events"])


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: set[WebSocket] = set()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self._connections.add(ws)
        _logger.debug("WebSocket connected (%d total)", len(self._connections))

    def disconnect(self, ws: WebSocket) -> None:
        self._connections.discard(ws)
        _logger.debug("WebSocket disconnected (%d remaining)", len(self._connections))

    async def broadcast(self, event: SymphEvent) -> None:
        payload = event.model_dump_json()
        stale: list[WebSocket] = []
        for ws in self._connections:
            try:
                await ws.send_text(payload)
            except Exception:
                stale.append(ws)
        for ws in stale:
            self.disconnect(ws)

    @property
    def active_count(self) -> int:
        return len(self._connections)


connection_manager = ConnectionManager()


async def _relay_handler(event: SymphEvent) -> None:
    await connection_manager.broadcast(event)


@router.websocket("/api/v1/events")
async def event_stream(ws: WebSocket) -> None:
    bus = event_bus_manager.bus
    bus.subscribe("*", _relay_handler)
    await connection_manager.connect(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        connection_manager.disconnect(ws)
        bus.unsubscribe("*", _relay_handler)
