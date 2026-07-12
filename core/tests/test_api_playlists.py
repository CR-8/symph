from __future__ import annotations

import pytest
from httpx import AsyncClient, ASGITransport

from symph.api.app import create_app
from symph.config.settings import SymphConfig
from symph.database.session import db_manager


@pytest.fixture
async def authed_client():
    cfg = SymphConfig(database={"url": "sqlite+aiosqlite://"}, auth={"enabled": True, "jwt_secret": "test-secret", "bcrypt_rounds": 4})
    app = create_app(cfg)
    await db_manager.create_all()

    async with db_manager.session_factory() as session:
        from symph.auth.service import AuthService
        from symph.database.models.user import User
        auth = AuthService(cfg)
        user = User(username="playlistuser", password_hash=auth.hash_password("password123"))
        session.add(user)
        await session.commit()
        await session.refresh(user)
        token = auth.create_access_token(user)

    transport = ASGITransport(app=app)
    headers = {"Authorization": f"Bearer {token}"}
    async with AsyncClient(transport=transport, base_url="http://test", headers=headers) as ac:
        yield ac
    await db_manager.close()


class TestPlaylistAPI:
    async def test_create_playlist(self, authed_client: AsyncClient) -> None:
        resp = await authed_client.post("/api/v1/playlists", json={"name": "My Playlist"})
        assert resp.status_code == 201
        assert resp.json()["name"] == "My Playlist"
        assert resp.json()["is_public"] is False

    async def test_list_playlists(self, authed_client: AsyncClient) -> None:
        resp1 = await authed_client.post("/api/v1/playlists", json={"name": "P1"})
        resp2 = await authed_client.post("/api/v1/playlists", json={"name": "P2"})
        assert resp1.status_code == 201
        assert resp2.status_code == 201
        resp = await authed_client.get("/api/v1/playlists")
        assert resp.status_code == 200
        assert resp.json()["total"] == 2

    async def test_get_playlist(self, authed_client: AsyncClient) -> None:
        create = await authed_client.post("/api/v1/playlists", json={"name": "Test"})
        pl_id = create.json()["id"]
        resp = await authed_client.get(f"/api/v1/playlists/{pl_id}")
        assert resp.status_code == 200
        assert resp.json()["name"] == "Test"

    async def test_update_playlist(self, authed_client: AsyncClient) -> None:
        create = await authed_client.post("/api/v1/playlists", json={"name": "Old"})
        pl_id = create.json()["id"]
        resp = await authed_client.put(f"/api/v1/playlists/{pl_id}", json={"name": "Updated"})
        assert resp.status_code == 200
        assert resp.json()["name"] == "Updated"

    async def test_delete_playlist(self, authed_client: AsyncClient) -> None:
        create = await authed_client.post("/api/v1/playlists", json={"name": "Delete"})
        pl_id = create.json()["id"]
        resp = await authed_client.delete(f"/api/v1/playlists/{pl_id}")
        assert resp.status_code == 204
