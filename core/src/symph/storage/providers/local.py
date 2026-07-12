from __future__ import annotations

import logging
import shutil
from collections.abc import AsyncIterator
from pathlib import Path

import aiofiles

_logger = logging.getLogger(__name__)


_CHUNK_SIZE = 65536


class LocalStorageProvider:
    def __init__(self, root_path: str, tier_id: str = "ssd") -> None:
        self._root = Path(root_path).expanduser().resolve()
        self._root.mkdir(parents=True, exist_ok=True)
        self._tier_id = tier_id

    def _resolve(self, path: str) -> Path:
        return (self._root / path).resolve()

    def _check_safe(self, resolved: Path) -> None:
        if not str(resolved).startswith(str(self._root)):
            msg = f"Path traversal detected: {resolved}"
            raise PermissionError(msg)

    async def read(self, path: str) -> AsyncIterator[bytes]:
        full = self._resolve(path)
        self._check_safe(full)
        async with aiofiles.open(full, "rb") as f:
            while chunk := await f.read(_CHUNK_SIZE):
                yield chunk

    async def write(self, path: str, data: bytes) -> int:
        full = self._resolve(path)
        self._check_safe(full)
        full.parent.mkdir(parents=True, exist_ok=True)
        async with aiofiles.open(full, "wb") as f:
            await f.write(data)
        return len(data)

    async def delete(self, path: str) -> bool:
        full = self._resolve(path)
        self._check_safe(full)
        if full.is_file():
            full.unlink()
            return True
        return False

    async def exists(self, path: str) -> bool:
        full = self._resolve(path)
        self._check_safe(full)
        return full.is_file()

    async def size(self, path: str) -> int:
        full = self._resolve(path)
        self._check_safe(full)
        return full.stat().st_size

    async def list_files(self, prefix: str = "") -> list[str]:
        base = self._resolve(prefix)
        if not base.is_dir():
            return []
        result: list[str] = []
        for f in base.rglob("*"):
            if f.is_file():
                rel = f.relative_to(self._root)
                result.append(str(rel.as_posix()))
        return result

    async def total_used(self) -> int:
        total = 0
        for f in self._root.rglob("*"):
            if f.is_file():
                total += f.stat().st_size
        return total

    async def total_capacity(self) -> int | None:
        try:
            usage = shutil.disk_usage(self._root)
            return usage.total
        except Exception:
            return None
