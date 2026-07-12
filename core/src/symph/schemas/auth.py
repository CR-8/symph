from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from symph.schemas.common import OrmBase


class RegisterRequest(BaseModel):
    username: str = Field(min_length=2, max_length=128, pattern=r"^[a-zA-Z0-9_]+$")
    password: str = Field(min_length=8, max_length=255)
    display_name: str | None = Field(default=None, max_length=255)
    email: str | None = Field(default=None, max_length=255)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserResponse(OrmBase):
    id: uuid.UUID
    username: str
    display_name: str | None = None
    email: str | None = None
    is_admin: bool = False
    created_at: datetime | None = None
    updated_at: datetime | None = None


class AuthRegisterRequest(RegisterRequest):
    pass


class AuthLoginRequest(BaseModel):
    username_or_email: str = Field(min_length=1)
    password: str = Field(min_length=1)


class AuthTokenResponse(TokenResponse):
    pass


class AuthRefreshRequest(BaseModel):
    refresh_token: str


class RefreshRequest(BaseModel):
    refresh_token: str


class UserUpdateRequest(BaseModel):
    username: str | None = Field(
        default=None, min_length=2, max_length=128, pattern=r"^[a-zA-Z0-9_]+$",
    )
    email: str | None = None
    password: str | None = Field(default=None, min_length=8, max_length=255)
