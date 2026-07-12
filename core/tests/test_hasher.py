from __future__ import annotations

import tempfile
from pathlib import Path

from symph.media.hasher import ContentHasher


class TestContentHasher:
    def setup_method(self) -> None:
        self.tmpdir = Path(tempfile.mkdtemp())

    def _write(self, name: str, content: bytes) -> Path:
        p = self.tmpdir / name
        p.write_bytes(content)
        return p

    async def test_fast_hash_returns_string(self) -> None:
        f = self._write("test.bin", b"hello world" * 1000)
        h = ContentHasher.fast_hash(f)
        assert isinstance(h, str)
        assert len(h) == 16

    async def test_fast_hash_deterministic(self) -> None:
        f = self._write("test2.bin", b"data" * 500)
        h1 = ContentHasher.fast_hash(f)
        h2 = ContentHasher.fast_hash(f)
        assert h1 == h2

    async def test_fast_hash_differs_for_diff_content(self) -> None:
        f1 = self._write("a.bin", b"hello" * 1000)
        f2 = self._write("b.bin", b"world" * 1000)
        assert ContentHasher.fast_hash(f1) != ContentHasher.fast_hash(f2)

    async def test_fast_hash_small_file(self) -> None:
        f = self._write("small.bin", b"tiny")
        h = ContentHasher.fast_hash(f)
        assert isinstance(h, str)
        assert len(h) == 16

    async def test_fast_hash_large_file(self) -> None:
        f = self._write("large.bin", b"x" * 200000)
        h = ContentHasher.fast_hash(f)
        assert isinstance(h, str)

    async def test_full_hash_returns_sha256(self) -> None:
        f = self._write("full.bin", b"test data for sha256" * 500)
        h = await ContentHasher.full_hash(f)
        assert isinstance(h, str)
        assert len(h) == 64

    async def test_full_hash_deterministic(self) -> None:
        f = self._write("full2.bin", b"deterministic" * 500)
        h1 = await ContentHasher.full_hash(f)
        h2 = await ContentHasher.full_hash(f)
        assert h1 == h2

    async def test_full_hash_differs(self) -> None:
        f1 = self._write("fa.bin", b"content a" * 500)
        f2 = self._write("fb.bin", b"content b" * 500)
        h1 = await ContentHasher.full_hash(f1)
        h2 = await ContentHasher.full_hash(f2)
        assert h1 != h2

    async def test_fast_and_full_differ(self) -> None:
        f = self._write("both.bin", b"same file" * 500)
        fast = ContentHasher.fast_hash(f)
        full = await ContentHasher.full_hash(f)
        assert fast != full
