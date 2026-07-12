from __future__ import annotations

import asyncio
from collections.abc import Callable, Coroutine
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any

from watchfiles import awatch


class FileEventType(Enum):
    ADDED = "added"
    MODIFIED = "modified"
    DELETED = "deleted"


@dataclass
class FileEvent:
    type: FileEventType
    path: Path


EventHandler = Callable[[FileEvent], Coroutine[Any, Any, None]]


class Watcher:
    def __init__(self) -> None:
        self._handlers: list[EventHandler] = []
        self._task: asyncio.Task[Any] | None = None
        self._paths: list[Path] = []

    def add_handler(self, handler: EventHandler) -> None:
        self._handlers.append(handler)

    def remove_handler(self, handler: EventHandler) -> None:
        self._handlers.remove(handler)

    async def start(self, paths: list[Path]) -> None:
        self._paths = paths
        self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

    async def _run(self) -> None:
        str_paths = [str(p.expanduser().resolve()) for p in self._paths]
        async for changes in awatch(*str_paths):
            for change_type, change_path in changes:
                event = self._map_event(change_type, change_path)
                if event is None:
                    continue
                await self._dispatch(event)

    def _map_event(self, change_type: int, change_path: str) -> FileEvent | None:
        from watchfiles import Change
        mapping = {
            Change.added: FileEventType.ADDED,
            Change.modified: FileEventType.MODIFIED,
            Change.deleted: FileEventType.DELETED,
        }
        event_type = mapping.get(Change(change_type))
        if event_type is None:
            return None
        return FileEvent(type=event_type, path=Path(change_path))

    async def _dispatch(self, event: FileEvent) -> None:
        for handler in self._handlers:
            try:
                await handler(event)
            except Exception:
                pass
