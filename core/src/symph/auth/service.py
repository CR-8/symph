from __future__ import annotations

import logging
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
from jose import JWTError, jwt
from sqlalchemy import or_, select

from symph.config.settings import SymphConfig
from symph.database.models.user import User
from symph.database.session import db_manager

_logger = logging.getLogger(__name__)


class AuthService:
    def __init__(self, cfg: SymphConfig) -> None:
        self._cfg = cfg
        secret = cfg.auth.jwt_secret
        if not secret or secret == "change-me-in-production":
            secret = uuid.uuid4().hex
        self._secret = secret
        self._algorithm = cfg.auth.jwt_algorithm
        self._bcrypt_rounds = cfg.auth.bcrypt_rounds

    # ------------------------------------------------------------------
    # Password helpers
    # ------------------------------------------------------------------
    def _hash_password(self, password: str) -> str:
        salt = bcrypt.gensalt(rounds=self._bcrypt_rounds)
        return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

    def _verify_password(self, password: str, hashed: str) -> bool:
        try:
            return bool(bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8")))
        except Exception:
            return False

    hash_password = _hash_password
    verify_password = _verify_password

    # ------------------------------------------------------------------
    # JWT helpers
    # ------------------------------------------------------------------
    def create_access_token(self, user: User) -> str:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=self._cfg.auth.access_token_expire_minutes,
        )
        payload: dict[str, object] = {
            "sub": str(user.id),
            "username": user.username,
            "is_admin": user.is_admin,
            "exp": expire,
            "iat": datetime.now(timezone.utc),
            "type": "access",
        }
        return jwt.encode(payload, self._secret, algorithm=self._algorithm)

    def create_refresh_token(self, user: User) -> str:
        expire = datetime.now(timezone.utc) + timedelta(
            days=self._cfg.auth.refresh_token_expire_days,
        )
        payload: dict[str, object] = {
            "sub": str(user.id),
            "exp": expire,
            "iat": datetime.now(timezone.utc),
            "type": "refresh",
        }
        return jwt.encode(payload, self._secret, algorithm=self._algorithm)

    def decode_token(self, token: str) -> dict[str, object]:
        try:
            payload = jwt.decode(token, self._secret, algorithms=[self._algorithm])
            return dict(payload)
        except JWTError:
            return {}

    def get_user_id_from_token(self, token: str) -> uuid.UUID | None:
        payload = self.decode_token(token)
        sub = payload.get("sub")
        if sub is None:
            return None
        try:
            return uuid.UUID(str(sub))
        except (ValueError, TypeError):
            return None

    def get_current_user_id(self, token: str | None) -> uuid.UUID | None:
        if token is None:
            return None
        return self.get_user_id_from_token(token)

    # ------------------------------------------------------------------
    # Async DB operations
    # ------------------------------------------------------------------
    async def create_user(
        self,
        username: str,
        email: str | None = None,
        password: str = "",
        is_admin: bool = False,
    ) -> User:
        async with db_manager.session_factory() as session:
            existing = await session.execute(
                select(User).where(
                    or_(User.username == username, User.email == email),
                )
            )
            if existing.scalar_one_or_none():
                msg = "Username or email already taken"
                raise ValueError(msg)

            user = User(
                username=username,
                email=email,
                password_hash=self._hash_password(password),
                is_admin=is_admin,
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)

        await self._publish_event("UserCreated", {"user_id": str(user.id)})
        return user

    async def authenticate(self, username_or_email: str, password: str) -> User | None:
        async with db_manager.session_factory() as session:
            result = await session.execute(
                select(User).where(
                    or_(
                        User.username == username_or_email,
                        User.email == username_or_email,
                    ),
                )
            )
            user = result.scalar_one_or_none()
            if user is None or not self._verify_password(password, user.password_hash or ""):
                await self._publish_event("AuthenticationFailed", {"username": username_or_email})
                return None
            await self._publish_event("UserLoggedIn", {"user_id": str(user.id)})
            return user

    async def create_token(self, user: User) -> tuple[str, str]:
        access = self.create_access_token(user)
        refresh = self.create_refresh_token(user)
        await self._publish_event("TokenRefreshed", {"user_id": str(user.id)})
        return access, refresh

    async def refresh_token(self, refresh_token_str: str) -> tuple[str, str]:
        payload = self.decode_token(refresh_token_str)
        if payload.get("type") != "refresh":
            msg = "Invalid refresh token"
            raise ValueError(msg)

        user_id = self.get_user_id_from_token(refresh_token_str)
        if user_id is None:
            msg = "Invalid refresh token"
            raise ValueError(msg)

        async with db_manager.session_factory() as session:
            user = await session.get(User, user_id)

        if user is None:
            msg = "User not found"
            raise ValueError(msg)

        return await self.create_token(user)

    async def get_user(self, user_id: uuid.UUID) -> User | None:
        async with db_manager.session_factory() as session:
            return await session.get(User, user_id)

    async def update_user(self, user_id: uuid.UUID, **kwargs: object) -> User:
        async with db_manager.session_factory() as session:
            user = await session.get(User, user_id)
            if user is None:
                msg = "User not found"
                raise ValueError(msg)
            for key, value in kwargs.items():
                if key == "password":
                    setattr(user, "password_hash", self._hash_password(str(value)))
                else:
                    setattr(user, key, value)
            await session.commit()
            await session.refresh(user)
            return user

    async def delete_user(self, user_id: uuid.UUID) -> None:
        async with db_manager.session_factory() as session:
            user = await session.get(User, user_id)
            if user:
                await session.delete(user)
                await session.commit()
                await self._publish_event("UserDeleted", {"user_id": str(user_id)})

    async def list_users(self) -> list[User]:
        async with db_manager.session_factory() as session:
            result = await session.execute(select(User))
            return list(result.scalars().all())

    # ------------------------------------------------------------------
    # Event publishing helper
    # ------------------------------------------------------------------
    async def _publish_event(self, event_type: str, data: dict[str, object]) -> None:
        try:
            from symph.events.bus import event_bus_manager
            from symph.events.types import event

            await event_bus_manager.bus.publish(
                event(event_type, "auth", data={**data}),
            )
        except Exception:
            _logger.debug("Could not publish event %s (bus may not be initialized)", event_type)
