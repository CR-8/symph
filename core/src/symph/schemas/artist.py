from __future__ import annotations

from pydantic import BaseModel, Field

from symph.schemas.common import TimestampSchema, UUIDBaseSchema


class ArtistCreate(BaseModel):
    name: str = Field(min_length=1, max_length=512)
    sort_name: str | None = Field(default=None, max_length=512)
    mb_artist_id: str | None = Field(default=None, max_length=64)
    biography: str | None = None


class ArtistUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=512)
    sort_name: str | None = Field(default=None, max_length=512)
    mb_artist_id: str | None = Field(default=None, max_length=64)
    biography: str | None = None


class ArtistResponse(UUIDBaseSchema, TimestampSchema):
    name: str
    sort_name: str | None = None
    mb_artist_id: str | None = None
    biography: str | None = None
