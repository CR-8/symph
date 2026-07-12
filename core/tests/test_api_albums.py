from __future__ import annotations

import pytest
from httpx import AsyncClient, ASGITransport

from symph.api.app import create_app
from symph.config.settings import SymphConfig
from symph.database.session import db_manager


@pytest.fixture
async def client():
    cfg = SymphConfig(database={"url": "sqlite+aiosqlite://"}, auth={"mode": "none"})
    app = create_app(cfg)
    await db_manager.create_all()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    await db_manager.close()


class TestAlbumAPI:
    async def _create_artist(self, client: AsyncClient) -> str:
        resp = await client.post("/api/v1/artists", json={"name": "Album Artist"})
        return resp.json()["id"]

    async def test_create_album(self, client: AsyncClient) -> None:
        artist_id = await self._create_artist(client)
        resp = await client.post("/api/v1/albums", json={"name": "Test Album", "artist_id": artist_id})
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "Test Album"
        assert data["artist_id"] == artist_id

    async def test_list_albums(self, client: AsyncClient) -> None:
        artist_id = await self._create_artist(client)
        await client.post("/api/v1/albums", json={"name": "Album A", "artist_id": artist_id})
        await client.post("/api/v1/albums", json={"name": "Album B", "artist_id": artist_id})
        resp = await client.get("/api/v1/albums")
        assert resp.status_code == 200
        assert resp.json()["total"] == 2

    async def test_get_album(self, client: AsyncClient) -> None:
        artist_id = await self._create_artist(client)
        create = await client.post("/api/v1/albums", json={"name": "Get Album", "artist_id": artist_id})
        album_id = create.json()["id"]
        resp = await client.get(f"/api/v1/albums/{album_id}")
        assert resp.status_code == 200

    async def test_delete_album(self, client: AsyncClient) -> None:
        artist_id = await self._create_artist(client)
        create = await client.post("/api/v1/albums", json={"name": "Delete", "artist_id": artist_id})
        album_id = create.json()["id"]
        resp = await client.delete(f"/api/v1/albums/{album_id}")
        assert resp.status_code == 204
