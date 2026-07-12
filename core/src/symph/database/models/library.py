from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from symph.database.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from symph.database.models.media_item import MediaItem


class Library(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "libraries"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    path: Mapped[str] = mapped_column(String(2048), nullable=False)
    type: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default="music",
        comment="music, podcast, video, document, image",
    )
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    item_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    last_scanned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    items: Mapped[list[MediaItem]] = relationship(
        "MediaItem", back_populates="library", cascade="all, delete-orphan",
        lazy="selectin",
    )
