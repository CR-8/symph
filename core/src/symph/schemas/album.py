from __future__ import annotations

import uuid

from pydantic import BaseModel, Field

from symph.schemas.common import TimestampSchema, UUIDBaseSchema


class AlbumCreate(BaseModel):
    name: str = Field(min_length=1, max_length=512)
    artist_id: uuid.UUID
    sort_name: str | None = Field(default=None, max_length=512)
    year: int | None = Field(default=None, ge=1, le=2100)
    mb_album_id: str | None = Field(default=None, max_length=64)
    album_type: str | None = Field(default=None, max_length=32)


class AlbumUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=512)
    sort_name: str | None = Field(default=None, max_length=512)
    year: int | None = Field(default=None, ge=1, le=2100)
    mb_album_id: str | None = Field(default=None, max_length=64)
    album_type: str | None = Field(default=None, max_length=32)


class AlbumResponse(UUIDBaseSchema, TimestampSchema):
    name: str
    sort_name: str | None = None
    artist_id: uuid.UUID
    year: int | None = None
    mb_album_id: str | None = None
    album_type: str | None = None
    track_count: int = 0
