from __future__ import annotations

import uuid

from pydantic import BaseModel, Field

from symph.database.models.media_item import MediaType
from symph.schemas.common import OrmBase


class SearchQuery(BaseModel):
    q: str = Field(min_length=1, max_length=255)
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    media_type: MediaType | None = None
    library_id: uuid.UUID | None = None


class SearchResultItem(OrmBase):
    id: uuid.UUID
    title: str
    media_type: MediaType
    mime_type: str
    file_path: str
    duration: float | None = None
    size: int


class SearchResponse(BaseModel):
    items: list[SearchResultItem]
    total: int
    page: int
    page_size: int
    total_pages: int


class AutocompleteResponse(BaseModel):
    suggestions: list[str]
