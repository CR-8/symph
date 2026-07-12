from __future__ import annotations

import uuid
from datetime import datetime
from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class PaginationParams(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=50, ge=1, le=200)


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    total_pages: int


def paginate(items: list[T], total: int, page: int, page_size: int) -> PaginatedResponse[T]:
    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, (total + page_size - 1) // page_size),
    )


SortOrder = Literal["asc", "desc"]


class ErrorResponse(BaseModel):
    code: str
    message: str
    details: dict[str, object] = {}


class ErrorWrapper(BaseModel):
    error: ErrorResponse


class TimestampSchema(BaseModel):
    created_at: datetime | None = None
    updated_at: datetime | None = None


class OrmBase(BaseModel):
    model_config = {"from_attributes": True}


class UUIDBaseSchema(OrmBase):
    id: uuid.UUID
