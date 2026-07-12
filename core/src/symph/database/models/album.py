from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from symph.database.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from symph.database.models.artist import Artist
    from symph.database.models.media_item import Track


class Album(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "albums"

    name: Mapped[str] = mapped_column(String(512), nullable=False, index=True)
    sort_name: Mapped[str | None] = mapped_column(String(512))
    artist_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("artists.id", ondelete="CASCADE"),
        nullable=False,
    )
    year: Mapped[int | None] = mapped_column(Integer)
    mb_album_id: Mapped[str | None] = mapped_column(String(64))
    album_type: Mapped[str | None] = mapped_column(
        String(32),
        comment="album, single, ep, compilation",
    )
    track_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")

    artist: Mapped[Artist] = relationship("Artist", back_populates="albums", lazy="joined")
    tracks: Mapped[list[Track]] = relationship(
        "Track", back_populates="album", lazy="selectin",
    )
