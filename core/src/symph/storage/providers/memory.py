from __future__ import annotations

import logging
from collections.abc import AsyncIterator


_logger = logging.getLogger(__name__)

_CHUNK_SIZE = 65536


class MemoryCacheProvider:
    def __init__(self, max_size: int = 1073741824) -> None:
        self._max_size = max_size
        self._store: dict[str, bytes] = {}
        self._access_order: list[str] = []
        self._current_size: int = 0

    async def read(self, path: str) -> AsyncIterator[bytes]:
        data = self._store.get(path)
        if data is None:
            msg = f"Not in cache: {path}"
            raise FileNotFoundError(msg)
        self._touch(path)
        for i in range(0, len(data), _CHUNK_SIZE):
            yield data[i:i + _CHUNK_SIZE]

    async def write(self, path: str, data: bytes) -> int:
        if path in self._store:
            self._current_size -= len(self._store[path])
        else:
            while self._current_size + len(data) > self._max_size:
                self._evict_one()
        self._store[path] = data
        self._current_size += len(data)
        self._touch(path)
        return len(data)

    async def delete(self, path: str) -> bool:
        if path in self._store:
            self._current_size -= len(self._store[path])
            del self._store[path]
            self._access_order = [p for p in self._access_order if p != path]
            return True
        return False

    async def exists(self, path: str) -> bool:
        return path in self._store

    async def size(self, path: str) -> int:
        data = self._store.get(path)
        if data is None:
            raise FileNotFoundError(path)
        return len(data)

    async def list_files(self, prefix: str = "") -> list[str]:
        return [p for p in self._store if p.startswith(prefix)]

    async def total_used(self) -> int:
        return self._current_size

    async def total_capacity(self) -> int | None:
        return self._max_size

    def _touch(self, path: str) -> None:
        if path in self._access_order:
            self._access_order.remove(path)
        self._access_order.append(path)

    def _evict_one(self) -> None:
        if not self._access_order:
            return
        oldest = self._access_order.pop(0)
        data = self._store.pop(oldest, None)
        if data is not None:
            self._current_size -= len(data)
        _logger.debug("Evicted %s from cache (size=%d)", oldest, self._current_size)
