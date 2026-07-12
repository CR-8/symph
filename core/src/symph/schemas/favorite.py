from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel

from symph.schemas.common import UUIDBaseSchema


class FavoriteToggle(BaseModel):
    item_id: uuid.UUID


class FavoriteResponse(UUIDBaseSchema):
    user_id: uuid.UUID | None = None
    item_id: uuid.UUID
    created_at: datetime
