from __future__ import annotations

import uuid

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from symph.api.errors import AuthenticationError, AuthorizationError
from symph.auth.service import AuthService
from symph.database.models.user import User
from symph.database.session import db_manager

_bearer = HTTPBearer(auto_error=False)


# ------------------------------------------------------------------
# Backward-compatible CurrentUser wrapper
# ------------------------------------------------------------------
class CurrentUser:
    def __init__(self, user: User | None, token_payload: dict[str, object] | None = None) -> None:
        self._user = user
        self._token_payload = token_payload or {}

    @property
    def id(self) -> uuid.UUID | None:
        return self._user.id if self._user else None

    @property
    def user(self) -> User | None:
        return self._user

    @property
    def is_authenticated(self) -> bool:
        return self._user is not None

    @property
    def is_admin(self) -> bool:
        return self._user is not None and self._user.is_admin

    @property
    def username(self) -> str | None:
        return self._user.username if self._user else None


async def get_auth_service(request: Request) -> AuthService:
    cfg = request.app.state.config
    return AuthService(cfg)


# ------------------------------------------------------------------
# New-style dependencies that return User directly
# ------------------------------------------------------------------
async def get_optional_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    auth: AuthService = Depends(get_auth_service),
) -> User | None:
    if credentials is None:
        return None
    token = credentials.credentials
    user_id = auth.get_current_user_id(token)
    if user_id is None:
        return None
    async with db_manager.session_factory() as session:
        return await session.get(User, user_id)


async def get_current_user_obj(
    current: User | None = Depends(get_optional_current_user),
) -> User:
    if current is None:
        raise AuthenticationError("Authentication required")
    return current


async def get_current_admin_user(
    current: User = Depends(get_current_user_obj),
) -> User:
    if not current.is_admin:
        raise AuthorizationError("Admin access required")
    return current


# ------------------------------------------------------------------
# Legacy backward-compatible dependencies (return CurrentUser)
# ------------------------------------------------------------------
async def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    auth: AuthService = Depends(get_auth_service),
) -> CurrentUser:
    if credentials is None:
        return CurrentUser(user=None)
    token = credentials.credentials
    user_id = auth.get_current_user_id(token)
    if user_id is None:
        return CurrentUser(user=None)
    async with db_manager.session_factory() as session:
        user = await session.get(User, user_id)
        return CurrentUser(user=user)


async def get_current_user(
    current: CurrentUser = Depends(get_optional_user),
) -> CurrentUser:
    if not current.is_authenticated:
        raise AuthenticationError("Authentication required")
    return current


async def require_admin(
    current: CurrentUser = Depends(get_current_user),
) -> CurrentUser:
    if not current.is_admin:
        raise AuthorizationError("Admin access required")
    return current
