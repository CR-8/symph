from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from symph.database.base import Base, UUIDMixin

if TYPE_CHECKING:
    from symph.database.models.media_item import MediaItem
    from symph.database.models.user import User


class PlaybackHistory(Base, UUIDMixin):
    __tablename__ = "playback_history"

    user_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
    )
    item_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("media_items.id", ondelete="CASCADE"),
        nullable=False,
    )
    played_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    position: Mapped[float | None] = mapped_column(Float, comment="Position in seconds")
    duration: Mapped[float | None] = mapped_column(Float, comment="Total duration in seconds")
    completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    user: Mapped[User | None] = relationship("User", back_populates="playbacks")
    item: Mapped[MediaItem] = relationship("MediaItem", back_populates="playbacks")
