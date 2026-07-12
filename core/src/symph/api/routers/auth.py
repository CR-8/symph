from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from symph.api.errors import AuthenticationError, ConflictError
from symph.auth.deps import (
    CurrentUser,
    get_auth_service,
    get_current_user,
)
from symph.auth.service import AuthService
from symph.database.models.user import User
from symph.database.session import db_manager
from symph.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/register", status_code=201)
async def register(
    body: RegisterRequest,
    request: Request,
    auth: AuthService = Depends(get_auth_service),
) -> UserResponse:
    async with db_manager.session_factory() as session:
        from sqlalchemy import select

        existing = await session.execute(
            select(User).where(User.username == body.username)
        )
        if existing.scalar_one_or_none():
            raise ConflictError("Username already taken")

        user = User(
            username=body.username,
            display_name=body.display_name,
            email=body.email,
            password_hash=auth.hash_password(body.password),
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return UserResponse(
            id=user.id,
            username=user.username,
            display_name=user.display_name,
            email=user.email,
            is_admin=user.is_admin,
        )


@router.post("/login")
async def login(
    body: LoginRequest,
    request: Request,
    auth: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    async with db_manager.session_factory() as session:
        from sqlalchemy import select

        result = await session.execute(
            select(User).where(User.username == body.username)
        )
        user = result.scalar_one_or_none()

    if user is None or not auth.verify_password(body.password, user.password_hash or ""):
        raise AuthenticationError("Invalid username or password")

    access_token = auth.create_access_token(user)
    refresh_token = auth.create_refresh_token(user)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
    )


@router.post("/refresh")
async def refresh(
    body: dict[str, str],
    auth: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    token = body.get("refresh_token", "")
    payload = auth.decode_token(token)
    if payload.get("type") != "refresh":
        raise AuthenticationError("Invalid refresh token")

    user_id = auth.get_user_id_from_token(token)
    if user_id is None:
        raise AuthenticationError("Invalid refresh token")

    async with db_manager.session_factory() as session:
        user = await session.get(User, user_id)

    if user is None:
        raise AuthenticationError("User not found")

    access_token = auth.create_access_token(user)
    refresh_token = auth.create_refresh_token(user)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
    )


@router.get("/me")
async def me(
    current: CurrentUser = Depends(get_current_user),
) -> UserResponse:
    user = current.user
    if user is None:
        raise AuthenticationError("Not authenticated")
    return UserResponse(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        email=user.email,
        is_admin=user.is_admin,
    )
