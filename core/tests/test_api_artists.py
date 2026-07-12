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


class TestArtistAPI:
    async def test_list_artists_empty(self, client: AsyncClient) -> None:
        resp = await client.get("/api/v1/artists")
        assert resp.status_code == 200
        assert resp.json()["total"] == 0

    async def test_create_artist(self, client: AsyncClient) -> None:
        resp = await client.post("/api/v1/artists", json={"name": "Test Artist"})
        assert resp.status_code == 201
        assert resp.json()["name"] == "Test Artist"

    async def test_get_artist(self, client: AsyncClient) -> None:
        create = await client.post("/api/v1/artists", json={"name": "Get Test"})
        artist_id = create.json()["id"]
        resp = await client.get(f"/api/v1/artists/{artist_id}")
        assert resp.status_code == 200
        assert resp.json()["name"] == "Get Test"

    async def test_get_artist_not_found(self, client: AsyncClient) -> None:
        resp = await client.get("/api/v1/artists/00000000-0000-0000-0000-000000000000")
        assert resp.status_code == 404

    async def test_update_artist(self, client: AsyncClient) -> None:
        create = await client.post("/api/v1/artists", json={"name": "Old Name"})
        artist_id = create.json()["id"]
        resp = await client.put(f"/api/v1/artists/{artist_id}", json={"name": "New Name"})
        assert resp.status_code == 200
        assert resp.json()["name"] == "New Name"

    async def test_delete_artist(self, client: AsyncClient) -> None:
        create = await client.post("/api/v1/artists", json={"name": "Delete Me"})
        artist_id = create.json()["id"]
        resp = await client.delete(f"/api/v1/artists/{artist_id}")
        assert resp.status_code == 204
        get = await client.get(f"/api/v1/artists/{artist_id}")
        assert get.status_code == 404
