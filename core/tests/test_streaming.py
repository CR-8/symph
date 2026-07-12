from __future__ import annotations

import os
import uuid
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from symph.database.base import Base
from symph.database.models.media_item import MediaItem, MediaType
from symph.database.models.library import Library
from symph.streaming.range import parse_range_header, Range
from symph.streaming.transcoder import (
    TRANSCODE_FORMATS,
    NATIVE_AUDIO_FORMATS,
    needs_transcoding,
    cache_key,
    output_path,
)
from symph.streaming.service import StreamingService


class TestParseRangeHeader:
    def test_none(self) -> None:
        assert parse_range_header(None, 1000) is None

    def test_empty(self) -> None:
        assert parse_range_header("", 1000) is None

    def test_invalid_format(self) -> None:
        assert parse_range_header("invalid", 1000) is None
        assert parse_range_header("bytes=abc", 1000) is None

    def test_first_n_bytes(self) -> None:
        result = parse_range_header("bytes=0-499", 1000)
        assert result is not None
        assert len(result) == 1
        assert result[0].start == 0
        assert result[0].end == 499

    def test_open_ended_range(self) -> None:
        result = parse_range_header("bytes=500-", 1000)
        assert result is not None
        r = result[0]
        assert r.start == 500
        assert r.end is None

    def test_suffix_range(self) -> None:
        result = parse_range_header("bytes=-500", 1000)
        assert result is not None
        r = result[0]
        assert r.start is None
        assert r.end == 500

    def test_range_not_satisfiable_start(self) -> None:
        result = parse_range_header("bytes=1000-", 1000)
        assert result is not None
        assert len(result) == 0

    def test_range_not_satisfiable_end(self) -> None:
        result = parse_range_header("bytes=500-200", 1000)
        assert result is not None
        assert len(result) == 0


class TestRangeObject:
    def test_to_content_range_open(self) -> None:
        r = Range(500, None)
        assert r.to_content_range(1000) == "bytes 500-999/1000"

    def test_to_content_range_suffix(self) -> None:
        r = Range(None, 500)
        assert r.to_content_range(1000) == "bytes 500-999/1000"

    def test_to_content_range_exact(self) -> None:
        r = Range(100, 200)
        assert r.to_content_range(1000) == "bytes 100-200/1000"

    def test_length_open(self) -> None:
        r = Range(500, None)
        assert r.length(1000) == 500

    def test_length_exact(self) -> None:
        r = Range(100, 200)
        assert r.length(1000) == 101

    def test_length_suffix(self) -> None:
        r = Range(None, 500)
        assert r.length(1000) == 500


class TestTranscoder:
    def test_needs_transcoding_none_target(self) -> None:
        assert needs_transcoding("audio/flac", None) is False

    def test_needs_transcoding_different_format(self) -> None:
        assert needs_transcoding("audio/flac", "mp3") is True

    def test_needs_transcoding_same_format(self) -> None:
        assert needs_transcoding("audio/mpeg", "mp3") is False

    def test_needs_transcoding_unknown_target(self) -> None:
        assert needs_transcoding("audio/flac", "aac") is False

    def test_cache_key_consistency(self) -> None:
        k1 = cache_key("/path/to/file.flac", "mp3")
        k2 = cache_key("/path/to/file.flac", "mp3")
        assert k1 == k2

    def test_cache_key_different_formats(self) -> None:
        k1 = cache_key("/path/to/file.flac", "mp3")
        k2 = cache_key("/path/to/file.flac", "opus")
        assert k1 != k2

    def test_output_path(self) -> None:
        key = cache_key("/test.flac", "mp3")
        p = output_path(Path("/cache"), key, "mp3")
        assert p.name == f"{key}.mp3"
        assert p.parent.name == "cache"

    def test_native_formats_known(self) -> None:
        assert "audio/mpeg" in NATIVE_AUDIO_FORMATS
        assert "audio/flac" in NATIVE_AUDIO_FORMATS
        assert "audio/ogg" in NATIVE_AUDIO_FORMATS
        assert "audio/wav" in NATIVE_AUDIO_FORMATS

    def test_transcode_formats_known(self) -> None:
        assert TRANSCODE_FORMATS["mp3"] == "audio/mpeg"
        assert TRANSCODE_FORMATS["opus"] == "audio/ogg"


@pytest.fixture
async def session_and_item():
    engine = create_async_engine("sqlite+aiosqlite://", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as s:
        from symph.database.session import db_manager
        db_manager._engine = engine
        db_manager._session_factory = factory

        lib = Library(name="test", path="/tmp")
        s.add(lib)
        await s.commit()
        await s.refresh(lib)

        item = MediaItem(
            media_type=MediaType.TRACK,
            title="test_track.mp3",
            file_path=__file__,
            size=os.path.getsize(__file__),
            checksum="abc123",
            mime_type="audio/mpeg",
            library_id=lib.id,
        )
        s.add(item)
        await s.commit()
        await s.refresh(item)
        yield s, item, lib
    await engine.dispose()


class TestStreamingService:
    async def test_resolve_stream_direct(self, session_and_item) -> None:
        session, item, _ = session_and_item
        from symph.config.settings import SymphConfig
        cfg = SymphConfig()
        svc = StreamingService(session, cfg)
        result = await svc.resolve_stream(item.id)
        assert result.file_path == item.file_path
        assert result.mime_type == "audio/mpeg"
        assert result.file_size > 0
        assert result.title == "test_track.mp3"

    async def test_resolve_stream_not_found(self, session_and_item) -> None:
        session, _, _ = session_and_item
        from symph.api.errors import NotFoundError
        from symph.config.settings import SymphConfig
        cfg = SymphConfig()
        svc = StreamingService(session, cfg)
        with pytest.raises(NotFoundError):
            await svc.resolve_stream(uuid.uuid4())

    async def test_resolve_stream_file_missing(self, session_and_item) -> None:
        session, item, _ = session_and_item
        item.file_path = "/nonexistent/file.mp3"
        from symph.api.errors import NotFoundError
        from symph.config.settings import SymphConfig
        cfg = SymphConfig()
        svc = StreamingService(session, cfg)
        with pytest.raises(NotFoundError):
            await svc.resolve_stream(item.id)

    async def test_resolve_download(self, session_and_item) -> None:
        session, item, _ = session_and_item
        from symph.config.settings import SymphConfig
        cfg = SymphConfig()
        svc = StreamingService(session, cfg)
        result = await svc.resolve_download(item.id)
        assert result.file_path == item.file_path
        assert result.mime_type == "audio/mpeg"
        assert result.file_size > 0


class TestStreamingAPI:
    @pytest.fixture
    async def seeded_client(self):
        from httpx import AsyncClient, ASGITransport
        from symph.api.app import create_app
        from symph.config.settings import SymphConfig
        cfg = SymphConfig(
            database={"url": "sqlite+aiosqlite://"},
        )
        app = create_app(cfg)
        from symph.database.session import db_manager
        await db_manager.create_all()

        async with db_manager.session_factory() as session:
            from symph.database.models.library import Library
            lib = Library(name="test", path="/tmp")
            session.add(lib)
            await session.commit()
            await session.refresh(lib)

            item = MediaItem(
                media_type=MediaType.TRACK,
                title="test_track.mp3",
                file_path=__file__,
                size=os.path.getsize(__file__),
                checksum="abc123",
                mime_type="audio/mpeg",
                library_id=lib.id,
            )
            session.add(item)
            await session.commit()
            await session.refresh(item)
            self._item_id = item.id
            self._lib_id = lib.id

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac
        await db_manager.close()

    async def test_stream_returns_200(self, seeded_client) -> None:
        resp = await seeded_client.get(f"/api/v1/items/{self._item_id}/stream")
        assert resp.status_code == 200

    async def test_stream_returns_correct_content_type(self, seeded_client) -> None:
        resp = await seeded_client.get(f"/api/v1/items/{self._item_id}/stream")
        assert resp.headers.get("content-type", "").startswith("audio/mpeg")

    async def test_stream_range_request(self, seeded_client) -> None:
        resp = await seeded_client.get(
            f"/api/v1/items/{self._item_id}/stream",
            headers={"Range": "bytes=0-99"},
        )
        assert resp.status_code == 206
        assert len(resp.content) == 100
        assert "content-range" in resp.headers

    async def test_stream_unsatisfiable_range(self, seeded_client) -> None:
        resp = await seeded_client.get(
            f"/api/v1/items/{self._item_id}/stream",
            headers={"Range": "bytes=999999999-"},
        )
        assert resp.status_code == 416

    async def test_stream_not_found(self, seeded_client) -> None:
        resp = await seeded_client.get(f"/api/v1/items/{uuid.uuid4()}/stream")
        assert resp.status_code == 404

    async def test_download_returns_200(self, seeded_client) -> None:
        resp = await seeded_client.get(f"/api/v1/items/{self._item_id}/download")
        assert resp.status_code == 200
        assert resp.headers.get("content-disposition", "").startswith("attachment")

    async def test_download_not_found(self, seeded_client) -> None:
        resp = await seeded_client.get(f"/api/v1/items/{uuid.uuid4()}/download")
        assert resp.status_code == 404
