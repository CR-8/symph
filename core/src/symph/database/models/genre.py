from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from symph.database.base import Base, UUIDMixin

if TYPE_CHECKING:
    from symph.database.models.media_item import Track


class Genre(Base, UUIDMixin):
    __tablename__ = "genres"

    name: Mapped[str] = mapped_column(String(128), nullable=False, unique=True, index=True)
    mb_genre_id: Mapped[str | None] = mapped_column(String(64))

    tracks: Mapped[list[Track]] = relationship("Track", back_populates="genre", lazy="selectin")
