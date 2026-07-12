from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from symph.database.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from symph.database.models.media_item import MediaItem
    from symph.database.models.user import User


class Rating(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "ratings"

    user_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
    )
    item_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("media_items.id", ondelete="CASCADE"),
        nullable=False,
    )
    rating: Mapped[int] = mapped_column(Integer, nullable=False)

    user: Mapped[User | None] = relationship("User", back_populates="ratings")
    item: Mapped[MediaItem] = relationship("MediaItem", back_populates="ratings")
