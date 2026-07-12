from __future__ import annotations

import uuid

from pydantic import BaseModel, Field

from symph.schemas.common import TimestampSchema, UUIDBaseSchema


class PlaylistCreate(BaseModel):
    name: str = Field(min_length=1, max_length=512)
    description: str | None = None
    is_public: bool = False


class PlaylistUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=512)
    description: str | None = None
    is_public: bool | None = None


class PlaylistResponse(UUIDBaseSchema, TimestampSchema):
    name: str
    description: str | None = None
    owner_id: uuid.UUID | None = None
    is_public: bool = False
    track_count: int = 0
    duration: float | None = None


class PlaylistItemAdd(BaseModel):
    item_id: uuid.UUID
    position: int | None = Field(default=None, ge=0)


class PlaylistItemResponse(UUIDBaseSchema):
    playlist_id: uuid.UUID
    item_id: uuid.UUID
    position: int


class PlaylistReorder(BaseModel):
    item_ids: list[uuid.UUID]
