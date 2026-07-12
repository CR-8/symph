from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends

from symph.api.errors import AuthenticationError, ConflictError
from symph.auth.deps import (
    CurrentUser,
    get_auth_service,
    get_current_admin_user,
    get_current_user,
)
from symph.auth.service import AuthService
from symph.database.models.user import User
from symph.schemas.auth import (
    AuthRefreshRequest,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
    UserUpdateRequest,
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


def _user_to_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        email=user.email,
        is_admin=user.is_admin,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


@router.post("/register", status_code=201)
async def register(
    body: RegisterRequest,
    auth: AuthService = Depends(get_auth_service),
) -> dict[str, object]:
    try:
        user = await auth.create_user(
            username=body.username,
            email=body.email,
            password=body.password,
        )
    except ValueError as e:
        raise ConflictError(str(e))

    access, refresh = await auth.create_token(user)
    return {
        "user": _user_to_response(user).model_dump(),
        "access_token": access,
        "refresh_token": refresh,
        "token_type": "bearer",
    }


@router.post("/login")
async def login(
    body: LoginRequest,
    auth: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    user = await auth.authenticate(body.username, body.password)
    if user is None:
        raise AuthenticationError("Invalid username or password")

    access, refresh = await auth.create_token(user)
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        token_type="bearer",
    )


@router.post("/refresh")
async def refresh(
    body: AuthRefreshRequest,
    auth: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    try:
        access, refresh = await auth.refresh_token(body.refresh_token)
    except ValueError as e:
        raise AuthenticationError(str(e))

    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        token_type="bearer",
    )


@router.get("/me")
async def get_me(
    current: CurrentUser = Depends(get_current_user),
) -> UserResponse:
    return _user_to_response(current.user)  # type: ignore[arg-type]


@router.put("/me")
async def update_me(
    body: UserUpdateRequest,
    current: CurrentUser = Depends(get_current_user),
    auth: AuthService = Depends(get_auth_service),
) -> UserResponse:
    kwargs: dict[str, object] = {}
    if body.username is not None:
        kwargs["username"] = body.username
    if body.email is not None:
        kwargs["email"] = body.email
    if body.password is not None:
        kwargs["password"] = body.password

    user_id = current.id
    if user_id is None:
        raise AuthenticationError("Not authenticated")
    try:
        user = await auth.update_user(user_id, **kwargs)
    except ValueError as e:
        raise ConflictError(str(e))

    return _user_to_response(user)


@router.delete("/me", status_code=204)
async def delete_me(
    current: CurrentUser = Depends(get_current_user),
    auth: AuthService = Depends(get_auth_service),
) -> None:
    user_id = current.id
    if user_id is None:
        raise AuthenticationError("Not authenticated")
    await auth.delete_user(user_id)


@router.get("/users")
async def list_users(
    auth: AuthService = Depends(get_auth_service),
    current_user: User = Depends(get_current_admin_user),
) -> list[UserResponse]:
    users = await auth.list_users()
    return [_user_to_response(u) for u in users]


@router.delete("/users/{user_id}", status_code=204)
async def delete_user(
    user_id: str,
    auth: AuthService = Depends(get_auth_service),
    current_user: User = Depends(get_current_admin_user),
) -> None:
    try:
        uid = uuid.UUID(user_id)
    except ValueError:
        raise AuthenticationError("Invalid user ID")
    await auth.delete_user(uid)
