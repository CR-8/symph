from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from symph.database.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from symph.database.models.album import Album
    from symph.database.models.media_item import Track


class Artist(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "artists"

    name: Mapped[str] = mapped_column(String(512), nullable=False, index=True)
    sort_name: Mapped[str | None] = mapped_column(String(512))
    mb_artist_id: Mapped[str | None] = mapped_column(String(64))
    biography: Mapped[str | None] = mapped_column(Text)

    albums: Mapped[list[Album]] = relationship(
        "Album", back_populates="artist", cascade="all, delete-orphan",
        lazy="selectin",
    )
    tracks: Mapped[list[Track]] = relationship(
        "Track", back_populates="artist", lazy="selectin",
    )
