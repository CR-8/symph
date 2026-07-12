from __future__ import annotations

import uuid

import pytest
from httpx import AsyncClient, ASGITransport

from symph.api.app import create_app
from symph.config.settings import SymphConfig
from symph.database.session import db_manager
from symph.database.models.media_item import MediaItem, MediaType


@pytest.fixture
async def seeded_client():
    cfg = SymphConfig(database={"url": "sqlite+aiosqlite://"}, auth={"mode": "none"})
    app = create_app(cfg)
    await db_manager.create_all()

    lib_id = uuid.uuid4()
    async with db_manager.session_factory() as session:
        session.add_all([
            MediaItem(
                id=uuid.uuid4(), media_type=MediaType.TRACK,
                title="Bohemian Rhapsody", size=5000, checksum="a",
                mime_type="audio/mpeg", file_path="/music/bohemian.mp3",
                library_id=lib_id,
            ),
            MediaItem(
                id=uuid.uuid4(), media_type=MediaType.TRACK,
                title="Another One Bites the Dust", size=4000, checksum="b",
                mime_type="audio/mpeg", file_path="/music/another.mp3",
                library_id=lib_id,
            ),
            MediaItem(
                id=uuid.uuid4(), media_type=MediaType.VIDEO,
                title="Bohemian Rhapsody (Live)", size=8000, checksum="c",
                mime_type="video/mp4", file_path="/video/bohemian_live.mp4",
                library_id=lib_id,
            ),
        ])
        await session.commit()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    await db_manager.close()


class TestSearchAPI:
    async def test_search_by_title(self, seeded_client: AsyncClient) -> None:
        resp = await seeded_client.get("/api/v1/search/query", params={"q": "Bohemian", "use_fts": "false"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] >= 2

    async def test_search_no_results(self, seeded_client: AsyncClient) -> None:
        resp = await seeded_client.get("/api/v1/search/query", params={"q": "NonexistentXYZ"})
        assert resp.status_code == 200
        assert resp.json()["total"] == 0

    async def test_autocomplete(self, seeded_client: AsyncClient) -> None:
        resp = await seeded_client.get("/api/v1/search/autocomplete", params={"q": "Bo"})
        assert resp.status_code == 200
        suggestions = resp.json()["suggestions"]
        assert len(suggestions) >= 1
        assert any("Bohemian" in s for s in suggestions)

    async def test_search_with_media_type_filter(self, seeded_client: AsyncClient) -> None:
        resp = await seeded_client.get("/api/v1/search/query", params={"q": "Bohemian", "media_type": "music.track", "use_fts": "false"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
