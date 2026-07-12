from __future__ import annotations

import enum
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import JSON, Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from symph.database.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from symph.database.models.album import Album
    from symph.database.models.artist import Artist
    from symph.database.models.artwork import Artwork
    from symph.database.models.favorite import Favorite
    from symph.database.models.genre import Genre
    from symph.database.models.library import Library
    from symph.database.models.media_file import MediaFile
    from symph.database.models.playback import PlaybackHistory
    from symph.database.models.rating import Rating


class MediaType(str, enum.Enum):
    TRACK = "music.track"
    PODCAST_EPISODE = "podcast.episode"
    VIDEO = "video"
    DOCUMENT = "document"
    IMAGE = "image"


class MediaItem(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "media_items"

    media_type: Mapped[MediaType] = mapped_column(
        Enum(MediaType, name="media_type_enum"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(1024), nullable=False)
    sort_title: Mapped[str | None] = mapped_column(String(1024))
    description: Mapped[str | None] = mapped_column(Text)
    duration: Mapped[float | None] = mapped_column(Float)
    size: Mapped[int] = mapped_column(Integer, nullable=False)
    checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(2048), nullable=False)
    storage_provider_id: Mapped[str] = mapped_column(String(255), nullable=False, server_default="local")
    storage_tier: Mapped[str] = mapped_column(String(32), nullable=False, server_default="ssd")
    library_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("libraries.id", ondelete="CASCADE"),
        nullable=False,
    )
    metadata_: Mapped[dict[str, object] | None] = mapped_column("metadata", JSON)
    tags: Mapped[list[str] | None] = mapped_column(JSON)
    language: Mapped[str | None] = mapped_column(String(32))

    library: Mapped[Library] = relationship("Library", back_populates="items", lazy="joined")
    files: Mapped[list[MediaFile]] = relationship(
        "MediaFile", back_populates="item", cascade="all, delete-orphan",
        lazy="selectin",
    )
    artwork: Mapped[Artwork | None] = relationship(
        "Artwork", back_populates="item", uselist=False, cascade="all, delete-orphan",
    )
    playbacks: Mapped[list[PlaybackHistory]] = relationship(
        "PlaybackHistory", back_populates="item", cascade="all, delete-orphan",
        lazy="selectin",
    )
    favorites: Mapped[list[Favorite]] = relationship(
        "Favorite", back_populates="item", cascade="all, delete-orphan",
        lazy="selectin",
    )
    ratings: Mapped[list[Rating]] = relationship(
        "Rating", back_populates="item", cascade="all, delete-orphan",
        lazy="selectin",
    )

    __mapper_args__ = {
        "polymorphic_on": "media_type",
    }


class Track(MediaItem):
    __mapper_args__ = {"polymorphic_identity": MediaType.TRACK}

    track_number: Mapped[int | None] = mapped_column(Integer)
    disc_number: Mapped[int | None] = mapped_column(Integer, server_default="1")
    artist_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("artists.id", ondelete="SET NULL"),
    )
    album_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("albums.id", ondelete="SET NULL"),
    )
    genre_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("genres.id", ondelete="SET NULL"),
    )
    year: Mapped[int | None] = mapped_column(Integer)
    bitrate: Mapped[int | None] = mapped_column(Integer)
    sample_rate: Mapped[int | None] = mapped_column(Integer)
    isrc: Mapped[str | None] = mapped_column(String(32))
    mb_track_id: Mapped[str | None] = mapped_column(String(64))
    lyrics: Mapped[str | None] = mapped_column(Text)

    artist: Mapped[Artist | None] = relationship("Artist", back_populates="tracks", lazy="joined")
    album: Mapped[Album | None] = relationship("Album", back_populates="tracks", lazy="joined")
    genre: Mapped[Genre | None] = relationship("Genre", back_populates="tracks", lazy="joined")


class PodcastEpisode(MediaItem):
    __mapper_args__ = {"polymorphic_identity": MediaType.PODCAST_EPISODE}


class Video(MediaItem):
    __mapper_args__ = {"polymorphic_identity": MediaType.VIDEO}


class Document(MediaItem):
    __mapper_args__ = {"polymorphic_identity": MediaType.DOCUMENT}


class ImageItem(MediaItem):
    __mapper_args__ = {"polymorphic_identity": MediaType.IMAGE}
