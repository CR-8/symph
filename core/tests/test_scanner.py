from __future__ import annotations

import tempfile
from pathlib import Path

from symph.media.scanner import Scanner


class TestScanner:
    async def test_scan_empty_directory(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            result = await Scanner().scan_directory(
                library_path=path,
                library_id="test-lib",
            )
            assert result.files_scanned == 0
            assert result.new_files == 0
            assert result.errors == 0

    async def test_scan_ignores_unsupported_files(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            (path / "readme.txt").write_text("hello")
            (path / "data.bin").write_bytes(b"\x00" * 100)
            result = await Scanner().scan_directory(
                library_path=path,
                library_id="test-lib",
            )
            assert result.files_scanned == 0

    async def test_scan_single_file_mime_and_hashes(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            mp3 = path / "track.mp3"
            mp3.write_bytes(b"\xff\xfb\x90\x00" + b"\x00" * 500)
            result = await Scanner().scan_file(mp3)
            assert result.mime_type == "audio/mpeg"
            assert result.fast_hash != ""
            assert result.full_hash != ""
            assert result.error is not None

    async def test_scan_single_file_parse_failure(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            mp3 = path / "track.mp3"
            mp3.write_bytes(b"\xff\xfb\x90\x00" + b"\x00" * 500)
            result = await Scanner().scan_file(mp3)
            assert result.parsed is None
            assert "MPEG" in (result.error or "")

    async def test_scan_recursive(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            sub = path / "subdir"
            sub.mkdir()
            (sub / "song.txt").write_text("not media")
            supported = sub / "song.mp3"
            supported.write_bytes(b"\xff\xfb\x90\x00" + b"\x00" * 500)
            result = await Scanner().scan_directory(
                library_path=path,
                library_id="test-lib",
                recursive=True,
            )
            assert result.files_scanned == 1

    async def test_scan_non_recursive(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            sub = path / "subdir"
            sub.mkdir()
            (sub / "song.mp3").write_bytes(b"\xff\xfb\x90\x00" + b"\x00" * 500)
            result = await Scanner().scan_directory(
                library_path=path,
                library_id="test-lib",
                recursive=False,
            )
            assert result.files_scanned == 0

    async def test_scan_handles_parse_errors_gracefully(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            f = path / "corrupt.mp3"
            f.write_bytes(b"\x00" * 1000)
            result = await Scanner().scan_file(f)
            assert result.mime_type == "audio/mpeg"
            assert result.error is not None

    async def test_scan_directory_counts_parse_errors(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            (path / "track.mp3").write_bytes(b"\xff\xfb\x90\x00" + b"\x00" * 500)
            (path / "corrupt.mp3").write_bytes(b"\x00" * 1000)
            result = await Scanner().scan_directory(
                library_path=path,
                library_id="test-lib",
            )
            assert result.files_scanned == 2
            assert result.errors == 2
            assert result.new_files == 0
