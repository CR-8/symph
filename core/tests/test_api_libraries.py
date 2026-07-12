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


class TestLibraryAPI:
    async def test_list_libraries_empty(self, client: AsyncClient) -> None:
        resp = await client.get("/api/v1/libraries")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 0
        assert data["items"] == []

    async def test_create_library(self, client: AsyncClient) -> None:
        resp = await client.post("/api/v1/libraries", json={"name": "Music", "path": "/music", "type": "music"})
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "Music"
        assert data["path"] == "/music"
        assert data["type"] == "music"
        assert data["enabled"] is True

    async def test_create_duplicate_library(self, client: AsyncClient) -> None:
        await client.post("/api/v1/libraries", json={"name": "Music", "path": "/music"})
        resp = await client.post("/api/v1/libraries", json={"name": "Music", "path": "/other"})
        assert resp.status_code == 409

    async def test_get_library(self, client: AsyncClient) -> None:
        create = await client.post("/api/v1/libraries", json={"name": "Videos", "path": "/videos", "type": "video"})
        lib_id = create.json()["id"]
        resp = await client.get(f"/api/v1/libraries/{lib_id}")
        assert resp.status_code == 200
        assert resp.json()["name"] == "Videos"

    async def test_get_library_not_found(self, client: AsyncClient) -> None:
        resp = await client.get("/api/v1/libraries/00000000-0000-0000-0000-000000000000")
        assert resp.status_code == 404

    async def test_update_library(self, client: AsyncClient) -> None:
        create = await client.post("/api/v1/libraries", json={"name": "Old", "path": "/old"})
        lib_id = create.json()["id"]
        resp = await client.put(f"/api/v1/libraries/{lib_id}", json={"name": "New"})
        assert resp.status_code == 200
        assert resp.json()["name"] == "New"

    async def test_delete_library(self, client: AsyncClient) -> None:
        create = await client.post("/api/v1/libraries", json={"name": "Temp", "path": "/tmp"})
        lib_id = create.json()["id"]
        resp = await client.delete(f"/api/v1/libraries/{lib_id}")
        assert resp.status_code == 204
        get = await client.get(f"/api/v1/libraries/{lib_id}")
        assert get.status_code == 404
