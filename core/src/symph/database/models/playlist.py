from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from symph.database.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from symph.database.models.media_item import MediaItem
    from symph.database.models.user import User


class Playlist(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "playlists"

    name: Mapped[str] = mapped_column(String(512), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    owner_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
    )
    is_public: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    track_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    duration: Mapped[float | None] = mapped_column(Float)

    owner: Mapped[User | None] = relationship("User", back_populates="playlists", lazy="joined")
    items: Mapped[list[PlaylistItem]] = relationship(
        "PlaylistItem", back_populates="playlist", cascade="all, delete-orphan",
        order_by="PlaylistItem.position", lazy="selectin",
    )


class PlaylistItem(Base, UUIDMixin):
    __tablename__ = "playlist_items"

    playlist_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("playlists.id", ondelete="CASCADE"),
        nullable=False,
    )
    item_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("media_items.id", ondelete="CASCADE"),
        nullable=False,
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    added_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    playlist: Mapped[Playlist] = relationship("Playlist", back_populates="items")
    item: Mapped[MediaItem] = relationship("MediaItem", lazy="joined")
