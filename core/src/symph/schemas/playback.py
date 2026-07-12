from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from symph.schemas.common import UUIDBaseSchema


class PlaybackRecord(BaseModel):
    item_id: uuid.UUID
    position: float | None = Field(default=None, ge=0)
    duration: float | None = Field(default=None, ge=0)
    completed: bool = False


class PlaybackResponse(UUIDBaseSchema):
    user_id: uuid.UUID | None = None
    item_id: uuid.UUID
    played_at: datetime
    position: float | None = None
    duration: float | None = None
    completed: bool = False
