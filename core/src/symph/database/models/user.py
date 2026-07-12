from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from symph.database.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from symph.database.models.favorite import Favorite
    from symph.database.models.playback import PlaybackHistory
    from symph.database.models.playlist import Playlist
    from symph.database.models.rating import Rating


class User(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "users"

    username: Mapped[str] = mapped_column(
        String(128), nullable=False, unique=True, index=True,
    )
    display_name: Mapped[str | None] = mapped_column(String(255))
    email: Mapped[str | None] = mapped_column(String(255))
    password_hash: Mapped[str | None] = mapped_column(String(255))
    is_admin: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    last_login: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    playlists: Mapped[list[Playlist]] = relationship(
        "Playlist", back_populates="owner", lazy="selectin",
    )
    favorites: Mapped[list[Favorite]] = relationship(
        "Favorite", back_populates="user", cascade="all, delete-orphan",
        lazy="selectin",
    )
    ratings: Mapped[list[Rating]] = relationship(
        "Rating", back_populates="user", cascade="all, delete-orphan",
        lazy="selectin",
    )
    playbacks: Mapped[list[PlaybackHistory]] = relationship(
        "PlaybackHistory", back_populates="user", cascade="all, delete-orphan",
        lazy="selectin",
    )
