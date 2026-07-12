from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Protocol


@dataclass
class StorageTier:
    id: str
    label: str
    priority: int
    max_size: int | None = None
    cost_per_gb: float = 0.0
    read_latency_ms: float = 0.0
    write_latency_ms: float = 0.0
    is_cache: bool = False
    requires_network: bool = False


@dataclass
class StorageFileInfo:
    path: str
    size: int
    mime_type: str
    checksum: str
    tier_id: str


class IStorageProvider(Protocol):
    def read(self, path: str) -> AsyncIterator[bytes]: ...

    async def write(self, path: str, data: bytes) -> int: ...

    async def delete(self, path: str) -> bool: ...

    async def exists(self, path: str) -> bool: ...

    async def size(self, path: str) -> int: ...

    async def list_files(self, prefix: str = "") -> list[str]: ...

    async def total_used(self) -> int: ...

    async def total_capacity(self) -> int | None: ...
