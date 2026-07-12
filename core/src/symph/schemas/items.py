from __future__ import annotations

import uuid

from pydantic import BaseModel, Field

from symph.database.models.media_item import MediaType
from symph.schemas.common import TimestampSchema, UUIDBaseSchema


class MediaItemResponse(UUIDBaseSchema, TimestampSchema):
    media_type: MediaType
    title: str
    sort_title: str | None = None
    description: str | None = None
    duration: float | None = None
    size: int
    checksum: str
    mime_type: str
    file_path: str
    library_id: uuid.UUID


class TrackResponse(MediaItemResponse):
    track_number: int | None = None
    disc_number: int | None = None
    artist_id: uuid.UUID | None = None
    album_id: uuid.UUID | None = None
    genre_id: uuid.UUID | None = None
    year: int | None = None
    bitrate: int | None = None
    sample_rate: int | None = None
    isrc: str | None = None
    mb_track_id: str | None = None


class MediaItemListParams(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=50, ge=1, le=200)
    media_type: MediaType | None = None
    library_id: uuid.UUID | None = None
    artist_id: uuid.UUID | None = None
    album_id: uuid.UUID | None = None
    genre_id: uuid.UUID | None = None
    search: str | None = Field(default=None, max_length=255)
    sort_by: str = Field(default="title", max_length=64)
    sort_order: str = Field(default="asc", pattern="^(asc|desc)$")
