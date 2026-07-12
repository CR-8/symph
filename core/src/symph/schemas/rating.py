from __future__ import annotations

import uuid

from pydantic import BaseModel, Field

from symph.schemas.common import UUIDBaseSchema


class RatingSet(BaseModel):
    item_id: uuid.UUID
    rating: int = Field(ge=1, le=5)


class RatingResponse(UUIDBaseSchema):
    user_id: uuid.UUID | None = None
    item_id: uuid.UUID
    rating: int
