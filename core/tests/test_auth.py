from __future__ import annotations

import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from symph.api.app import create_app
from symph.auth.service import AuthService
from symph.config.settings import SymphConfig
from symph.database.base import Base
from symph.database.models.user import User
from symph.database.session import db_manager


@pytest.fixture
async def db():
    """Initialize the global db_manager with an in-memory SQLite database."""
    engine = create_async_engine("sqlite+aiosqlite://", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    db_manager._engine = engine
    db_manager._session_factory = factory
    yield
    await engine.dispose()
    db_manager._engine = None
    db_manager._session_factory = None


@pytest.fixture
def cfg():
    return SymphConfig(
        database={"url": "sqlite+aiosqlite://"},
        auth={"enabled": True, "jwt_secret": "test-key", "bcrypt_rounds": 4},
    )


class TestAuthService:
    def test_hash_and_verify(self, cfg: SymphConfig) -> None:
        svc = AuthService(cfg)
        hashed = svc.hash_password("mypassword")
        assert hashed != "mypassword"
        assert svc.verify_password("mypassword", hashed) is True
        assert svc.verify_password("wrong", hashed) is False

    async def test_create_and_decode_token(self, cfg: SymphConfig, db: None) -> None:
        svc = AuthService(cfg)
        user = await svc.create_user("tokenuser", "token@test.com", "password123")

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

    async def test_create_user(self, cfg: SymphConfig, db: None) -> None:
        svc = AuthService(cfg)
        user = await svc.create_user(
            username="newuser",
            email="new@example.com",
            password="strongpass123",
        )
        assert user.username == "newuser"
        assert user.email == "new@example.com"
        assert user.password_hash is not None
        assert user.password_hash != "strongpass123"
        assert svc.verify_password("strongpass123", user.password_hash) is True

    async def test_create_user_duplicate(self, cfg: SymphConfig, db: None) -> None:
        svc = AuthService(cfg)
        await svc.create_user("dupuser", "dup@example.com", "pass1234")
        with pytest.raises(ValueError, match="already taken"):
            await svc.create_user("dupuser", "other@example.com", "pass5678")

    async def test_authenticate_success(self, cfg: SymphConfig, db: None) -> None:
        svc = AuthService(cfg)
        await svc.create_user("authuser", "auth@example.com", "correctpw")
        user = await svc.authenticate("authuser", "correctpw")
        assert user is not None
        assert user.username == "authuser"

    async def test_authenticate_by_email(self, cfg: SymphConfig, db: None) -> None:
        svc = AuthService(cfg)
        await svc.create_user("emailuser", "email@example.com", "mypassword")
        user = await svc.authenticate("email@example.com", "mypassword")
        assert user is not None
        assert user.username == "emailuser"

    async def test_authenticate_wrong_password(self, cfg: SymphConfig, db: None) -> None:
        svc = AuthService(cfg)
        await svc.create_user("failuser", "fail@example.com", "correctpass")
        user = await svc.authenticate("failuser", "wrongpass")
        assert user is None

    async def test_authenticate_unknown_user(self, cfg: SymphConfig, db: None) -> None:
        svc = AuthService(cfg)
        user = await svc.authenticate("nobody", "password")
        assert user is None

    async def test_refresh_token_flow(self, cfg: SymphConfig, db: None) -> None:
        svc = AuthService(cfg)
        user = await svc.create_user("refreshflow", "refresh@test.com", "password123")

        _, refresh = await svc.create_token(user)
        new_access, new_refresh = await svc.refresh_token(refresh)

        assert len(new_access) > 20
        assert len(new_refresh) > 20
        assert svc.decode_token(new_access).get("type") == "access"
        assert svc.decode_token(new_refresh).get("type") == "refresh"

    async def test_refresh_token_invalid(self, cfg: SymphConfig) -> None:
        svc = AuthService(cfg)
        with pytest.raises(ValueError, match="Invalid refresh token"):
            await svc.refresh_token("garbage-token")

    async def test_get_user(self, cfg: SymphConfig, db: None) -> None:
        svc = AuthService(cfg)
        created = await svc.create_user("gettable", "get@example.com", "password")
        fetched = await svc.get_user(created.id)
        assert fetched is not None
        assert fetched.id == created.id

    async def test_get_user_not_found(self, cfg: SymphConfig, db: None) -> None:
        svc = AuthService(cfg)
        result = await svc.get_user(uuid.uuid4())
        assert result is None

    async def test_update_user(self, cfg: SymphConfig, db: None) -> None:
        svc = AuthService(cfg)
        user = await svc.create_user("updatable", "update@example.com", "password")
        updated = await svc.update_user(user.id, username="updatedname")
        assert updated.username == "updatedname"
        assert updated.id == user.id

    async def test_update_user_password(self, cfg: SymphConfig, db: None) -> None:
        svc = AuthService(cfg)
        user = await svc.create_user("passupdate", "pass@example.com", "oldpass")
        updated = await svc.update_user(user.id, password="newpass")
        assert svc.verify_password("newpass", updated.password_hash) is True
        assert svc.verify_password("oldpass", updated.password_hash) is False

    async def test_delete_user(self, cfg: SymphConfig, db: None) -> None:
        svc = AuthService(cfg)
        user = await svc.create_user("deletable", "delete@example.com", "password")
        await svc.delete_user(user.id)
        fetched = await svc.get_user(user.id)
        assert fetched is None

    async def test_list_users(self, cfg: SymphConfig, db: None) -> None:
        svc = AuthService(cfg)
        await svc.create_user("listuser1", "list1@example.com", "password")
        await svc.create_user("listuser2", "list2@example.com", "password")
        users = await svc.list_users()
        assert len(users) >= 2


class TestAuthAPI:
    @pytest.fixture
    async def client(self):
        cfg = SymphConfig(
            database={"url": "sqlite+aiosqlite://"},
            auth={"enabled": True, "jwt_secret": "test-secret", "bcrypt_rounds": 4},
        )
        app = create_app(cfg)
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
        assert data["user"]["username"] == "newuser"
        assert "id" in data["user"]
        assert "access_token" in data
        assert "refresh_token" in data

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
        reg = await client.post("/api/v1/auth/register", json={
            "username": "meuser",
            "password": "strongpass123",
        })
        token = reg.json()["access_token"]
        resp = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 200
        assert resp.json()["username"] == "meuser"

    async def test_me_unauthorized(self, client: AsyncClient) -> None:
        resp = await client.get("/api/v1/auth/me")
        assert resp.status_code == 401

    async def test_refresh_token(self, client: AsyncClient) -> None:
        reg = await client.post("/api/v1/auth/register", json={
            "username": "refreshuser",
            "password": "strongpass123",
        })
        refresh = reg.json()["refresh_token"]
        resp = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
        assert resp.status_code == 200
        assert "access_token" in resp.json()

    async def test_update_me(self, client: AsyncClient) -> None:
        reg = await client.post("/api/v1/auth/register", json={
            "username": "updateuser",
            "password": "strongpass123",
        })
        token = reg.json()["access_token"]
        resp = await client.put("/api/v1/auth/me", json={
            "username": "updateduser",
        }, headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 200
        assert resp.json()["username"] == "updateduser"

    async def test_delete_me(self, client: AsyncClient) -> None:
        reg = await client.post("/api/v1/auth/register", json={
            "username": "deleteme",
            "password": "strongpass123",
        })
        token = reg.json()["access_token"]
        resp = await client.delete("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 204

    async def test_list_users_admin(self, client: AsyncClient) -> None:
        cfg = SymphConfig(
            database={"url": "sqlite+aiosqlite://"},
            auth={"enabled": True, "jwt_secret": "test-secret", "bcrypt_rounds": 4},
        )
        svc = AuthService(cfg)
        admin = await svc.create_user("adminuser", "admin@test.com", "adminpass", is_admin=True)
        access = svc.create_access_token(admin)

        resp = await client.get("/api/v1/auth/users", headers={"Authorization": f"Bearer {access}"})
        assert resp.status_code == 200
        users = resp.json()
        assert isinstance(users, list)
        assert any(u["username"] == "adminuser" for u in users)

    async def test_list_users_forbidden(self, client: AsyncClient) -> None:
        reg = await client.post("/api/v1/auth/register", json={
            "username": "regularuser",
            "password": "strongpass123",
        })
        token = reg.json()["access_token"]
        resp = await client.get("/api/v1/auth/users", headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 403

    async def test_delete_user_admin(self, client: AsyncClient) -> None:
        cfg = SymphConfig(
            database={"url": "sqlite+aiosqlite://"},
            auth={"enabled": True, "jwt_secret": "test-secret", "bcrypt_rounds": 4},
        )
        svc = AuthService(cfg)
        admin = await svc.create_user("admin2", "admin2@test.com", "adminpass", is_admin=True)
        target = await svc.create_user("target", "target@test.com", "pass")
        access = svc.create_access_token(admin)

        resp = await client.delete(
            f"/api/v1/auth/users/{target.id}",
            headers={"Authorization": f"Bearer {access}"},
        )
        assert resp.status_code == 204

        fetched = await svc.get_user(target.id)
        assert fetched is None
