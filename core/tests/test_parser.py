from __future__ import annotations

from pathlib import Path

import pytest

from symph.media.mime import detect_mime
from symph.media.parser import AudioParser, MediaParser, VideoParser


class TestAudioParser:
    @pytest.fixture
    def parser(self) -> AudioParser:
        return AudioParser()

    async def test_parse_nonexistent_file(self, parser: AudioParser) -> None:
        path = Path("/nonexistent/test.flac")
        with pytest.raises(Exception):
            await parser.parse(path)


class TestVideoParser:
    @pytest.fixture
    def parser(self) -> VideoParser:
        return VideoParser()

    async def test_parse_nonexistent_file(self, parser: VideoParser) -> None:
        path = Path("/nonexistent/test.mp4")
        result = await parser.parse(path)
        assert result.title == "test"
        assert result.media_type == "video"


class TestMediaParser:
    @pytest.fixture
    def parser(self) -> MediaParser:
        return MediaParser()

    async def test_unsupported_type(self, parser: MediaParser) -> None:
        path = Path("/nonexistent/file.txt")
        mime = detect_mime(path)
        assert mime is None
        with pytest.raises(Exception):
            await parser.parse(path, "application/octet-stream")

    async def test_image_parser(self, parser: MediaParser) -> None:
        path = Path("/nonexistent/photo.jpg")
        result = await parser.parse(path, "image/jpeg")
        assert result.media_type == "image"
        assert result.title == "photo"


class TestMediaParserEdgeCases:
    async def test_unknown_mime_still_routes(self) -> None:
        parser = MediaParser()
        path = Path("/nonexistent/test.mp3")
        with pytest.raises(Exception):
            await parser.parse(path, "application/x-binary")
