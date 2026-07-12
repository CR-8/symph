from __future__ import annotations

import hashlib
from pathlib import Path

import aiofiles

CHUNK_SIZE = 65536


class ContentHasher:
    @staticmethod
    def fast_hash(path: Path) -> str:
        size = path.stat().st_size
        if size <= CHUNK_SIZE * 2:
            data = path.read_bytes()
            return hashlib.blake2b(data, digest_size=8).hexdigest()
        with open(path, "rb") as f:
            head = f.read(CHUNK_SIZE)
            f.seek(-CHUNK_SIZE, 2)
            tail = f.read(CHUNK_SIZE)
        combined = head + tail + str(size).encode()
        return hashlib.blake2b(combined, digest_size=8).hexdigest()

    @staticmethod
    async def full_hash(path: Path) -> str:
        h = hashlib.sha256()
        async with aiofiles.open(path, "rb") as f:
            while chunk := await f.read(8192):
                h.update(chunk)
        return h.hexdigest()
