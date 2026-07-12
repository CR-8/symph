from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from symph.schemas.common import TimestampSchema, UUIDBaseSchema


class LibraryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    path: str = Field(min_length=1, max_length=2048)
    type: str = Field(default="music", max_length=32)


class LibraryUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    path: str | None = Field(default=None, min_length=1, max_length=2048)
    type: str | None = Field(default=None, max_length=32)
    enabled: bool | None = None


class LibraryResponse(UUIDBaseSchema, TimestampSchema):
    name: str
    path: str
    type: str
    enabled: bool
    last_scanned_at: datetime | None = None
