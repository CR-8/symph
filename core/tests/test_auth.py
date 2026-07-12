from __future__ import annotations

import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from symph.api.app import create_app
from symph.auth.service import AuthService
from symph.config.settings import SymphConfig
from symph.database.base import Base
from symph.database.models.user import User


@pytest.fixture
async def engine():
    eng = create_async_engine("sqlite+aiosqlite://", echo=False)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest.fixture
async def session(engine):
    factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as s:
        yield s


@pytest.fixture
def cfg():
    return SymphConfig(database={"url": "sqlite+aiosqlite://"}, auth={"mode": "jwt", "secret_key": "test-key"})


class TestAuthService:
    def test_hash_and_verify(self, cfg: SymphConfig) -> None:
        svc = AuthService(cfg)
        hashed = svc.hash_password("mypassword")
        assert hashed != "mypassword"
        assert svc.verify_password("mypassword", hashed) is True
        assert svc.verify_password("wrong", hashed) is False

    async def test_create_and_decode_token(self, cfg: SymphConfig, session: AsyncSession) -> None:
        svc = AuthService(cfg)
        user = User(username="tokenuser", password_hash=svc.hash_password("pw"))
        session.add(user)
        await session.commit()

        token = svc.create_access_token(user)
        assert isinstance(token, str) and len(token) > 20

        user_id = svc.get_user_id_from_token(token)
        assert user_id == user.id

        decoded = svc.decode_token(token)
        assert decoded.get("username") == "tokenuser"
        assert decoded.get("type") == "access"

    def test_refresh_token(self, cfg: SymphConfig) -> None:
        svc = AuthService(cfg)
        user = User(username="refreshuser", password_hash="")
        token = svc.create_refresh_token(user)
        decoded = svc.decode_token(token)
        assert decoded.get("type") == "refresh"

    def test_invalid_token(self, cfg: SymphConfig) -> None:
        svc = AuthService(cfg)
        result = svc.decode_token("invalid-token")
        assert result == {}
        assert svc.get_user_id_from_token("bad") is None


class TestAuthAPI:
    @pytest.fixture
    async def client(self):
        cfg = SymphConfig(
            database={"url": "sqlite+aiosqlite://"},
            auth={"mode": "jwt", "secret_key": "test-secret"},
        )
        app = create_app(cfg)
        from symph.database.session import db_manager
        await db_manager.create_all()
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac
        await db_manager.close()

    async def test_register(self, client: AsyncClient) -> None:
        resp = await client.post("/api/v1/auth/register", json={
            "username": "newuser",
            "password": "strongpass123",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["username"] == "newuser"
        assert "id" in data

    async def test_register_duplicate(self, client: AsyncClient) -> None:
        await client.post("/api/v1/auth/register", json={
            "username": "dupuser",
            "password": "strongpass123",
        })
        resp = await client.post("/api/v1/auth/register", json={
            "username": "dupuser",
            "password": "otherpass456",
        })
        assert resp.status_code == 409

    async def test_login(self, client: AsyncClient) -> None:
        await client.post("/api/v1/auth/register", json={
            "username": "loginuser",
            "password": "strongpass123",
        })
        resp = await client.post("/api/v1/auth/login", json={
            "username": "loginuser",
            "password": "strongpass123",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

    async def test_login_wrong_password(self, client: AsyncClient) -> None:
        await client.post("/api/v1/auth/register", json={
            "username": "failuser",
            "password": "correctpass123",
        })
        resp = await client.post("/api/v1/auth/login", json={
            "username": "failuser",
            "password": "wrongpass456",
        })
        assert resp.status_code == 401

    async def test_me(self, client: AsyncClient) -> None:
        await client.post("/api/v1/auth/register", json={
            "username": "meuser",
            "password": "strongpass123",
        })
        login = await client.post("/api/v1/auth/login", json={
            "username": "meuser",
            "password": "strongpass123",
        })
        token = login.json()["access_token"]
        resp = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 200
        assert resp.json()["username"] == "meuser"

    async def test_me_unauthorized(self, client: AsyncClient) -> None:
        resp = await client.get("/api/v1/auth/me")
        assert resp.status_code == 401

    async def test_refresh_token(self, client: AsyncClient) -> None:
        await client.post("/api/v1/auth/register", json={
            "username": "refreshuser",
            "password": "strongpass123",
        })
        login = await client.post("/api/v1/auth/login", json={
            "username": "refreshuser",
            "password": "strongpass123",
        })
        refresh = login.json()["refresh_token"]
        resp = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
        assert resp.status_code == 200
        assert "access_token" in resp.json()
