from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from passlib.context import CryptContext
from jose import JWTError, jwt

from symph.config.settings import SymphConfig
from symph.database.models.user import User


_pwd_ctx = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


class AuthService:
    def __init__(self, cfg: SymphConfig) -> None:
        self._cfg = cfg
        secret = cfg.auth.secret_key
        if not secret:
            secret = uuid.uuid4().hex
        self._secret = secret
        self._algorithm = "HS256"

    def hash_password(self, password: str) -> str:
        return _pwd_ctx.hash(password)

    def verify_password(self, plain: str, hashed: str) -> bool:
        return _pwd_ctx.verify(plain, hashed)

    def create_access_token(self, user: User) -> str:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=self._cfg.auth.token_expire_minutes,
        )
        payload = {
            "sub": str(user.id),
            "username": user.username,
            "is_admin": user.is_admin,
            "exp": expire,
            "type": "access",
        }
        return jwt.encode(payload, self._secret, algorithm=self._algorithm)

    def create_refresh_token(self, user: User) -> str:
        expire = datetime.now(timezone.utc) + timedelta(
            days=self._cfg.auth.refresh_expire_days,
        )
        payload = {
            "sub": str(user.id),
            "exp": expire,
            "type": "refresh",
        }
        return jwt.encode(payload, self._secret, algorithm=self._algorithm)

    def decode_token(self, token: str) -> dict[str, object]:
        try:
            payload = jwt.decode(token, self._secret, algorithms=[self._algorithm])
            return payload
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
