from __future__ import annotations


import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.orm import selectinload


from symph.database.base import Base
from symph.database.models import (
    Album,
    Artist,
    Favorite,
    Genre,
    Library,
    MediaItem,
    MediaType,
    PlaybackHistory,
    Playlist,
    PlaylistItem,
    Plugin,
    Rating,
    Track,
    User,
)


@pytest.fixture
async def engine():
    engine = create_async_engine("sqlite+aiosqlite://", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture
async def session(engine: AsyncEngine):
    async with AsyncSession(engine, expire_on_commit=False) as session:
        yield session


class TestModels:
    async def test_create_library(self, session: AsyncSession) -> None:
        lib = Library(name="Music", path="/media/music", type="music")
        session.add(lib)
        await session.commit()

        result = await session.get(Library, lib.id)
        assert result is not None
        assert result.name == "Music"
        assert result.path == "/media/music"
        assert result.enabled is True

    async def test_create_artist(self, session: AsyncSession) -> None:
        artist = Artist(name="Test Artist", sort_name="Artist, Test")
        session.add(artist)
        await session.commit()

        result = await session.get(Artist, artist.id)
        assert result is not None
        assert result.name == "Test Artist"

    async def test_create_album(self, session: AsyncSession) -> None:
        artist = Artist(name="Album Artist")
        session.add(artist)
        await session.flush()

        album = Album(name="Test Album", artist_id=artist.id, year=2024, track_count=10)
        session.add(album)
        await session.commit()

        result = await session.get(Album, album.id)
        assert result is not None
        assert result.name == "Test Album"
        assert result.year == 2024
        assert result.artist.name == "Album Artist"

    async def test_create_track(self, session: AsyncSession) -> None:
        lib = Library(name="Lib", path="/media", type="music")
        session.add(lib)
        await session.flush()

        track = Track(
            media_type=MediaType.TRACK,
            title="Test Track",
            size=1024,
            checksum="abc123",
            mime_type="audio/flac",
            file_path="/media/test.flac",
            library_id=lib.id,
            track_number=1,
            disc_number=1,
            year=2024,
            bitrate=1411,
            sample_rate=44100,
        )
        session.add(track)
        await session.commit()

        result = await session.get(Track, track.id)
        assert result is not None
        assert result.title == "Test Track"
        assert result.media_type == MediaType.TRACK
        assert result.track_number == 1

    async def test_media_item_polymorphic_query(self, session: AsyncSession) -> None:
        lib = Library(name="Lib", path="/media", type="music")
        session.add(lib)
        await session.flush()

        track = Track(
            media_type=MediaType.TRACK,
            title="Poly Track",
            size=2048,
            checksum="def456",
            mime_type="audio/mp3",
            file_path="/media/poly.mp3",
            library_id=lib.id,
        )
        session.add(track)
        await session.commit()

        result = await session.get(MediaItem, track.id)
        assert result is not None
        assert isinstance(result, Track)
        assert result.title == "Poly Track"

    async def test_create_genre(self, session: AsyncSession) -> None:
        genre = Genre(name="Rock")
        session.add(genre)
        await session.commit()

        result = await session.get(Genre, genre.id)
        assert result is not None
        assert result.name == "Rock"

    async def test_create_user(self, session: AsyncSession) -> None:
        user = User(username="testuser", display_name="Test User", is_admin=False)
        session.add(user)
        await session.commit()

        result = await session.get(User, user.id)
        assert result is not None
        assert result.username == "testuser"
        assert result.enabled is True

    async def test_create_playlist(self, session: AsyncSession) -> None:
        user = User(username="playlist_owner")
        session.add(user)
        await session.flush()

        playlist = Playlist(name="Favorites", owner_id=user.id, is_public=True)
        session.add(playlist)
        await session.commit()

        result = await session.get(Playlist, playlist.id)
        assert result is not None
        assert result.name == "Favorites"
        assert result.owner.username == "playlist_owner"

    async def test_create_playlist_item(self, session: AsyncSession) -> None:
        lib = Library(name="Lib", path="/media", type="music")
        session.add(lib)
        await session.flush()

        track = Track(
            media_type=MediaType.TRACK,
            title="Playlist Track",
            size=512,
            checksum="ghi789",
            mime_type="audio/ogg",
            file_path="/media/track.ogg",
            library_id=lib.id,
        )
        session.add(track)
        await session.flush()

        playlist = Playlist(name="Test Playlist")
        session.add(playlist)
        await session.flush()

        pi = PlaylistItem(playlist_id=playlist.id, item_id=track.id, position=1)
        session.add(pi)
        await session.commit()

        result = await session.get(PlaylistItem, pi.id)
        assert result is not None
        assert result.position == 1
        assert result.item.title == "Playlist Track"

    async def test_create_favorite(self, session: AsyncSession) -> None:
        lib = Library(name="Lib", path="/media", type="music")
        session.add(lib)
        await session.flush()

        track = Track(
            media_type=MediaType.TRACK,
            title="Favorite Track",
            size=256,
            checksum="fav123",
            mime_type="audio/flac",
            file_path="/media/fav.flac",
            library_id=lib.id,
        )
        session.add(track)
        await session.flush()

        fav = Favorite(item_id=track.id)
        session.add(fav)
        await session.commit()

        result = await session.get(Favorite, fav.id)
        assert result is not None
        assert result.item.title == "Favorite Track"

    async def test_create_rating(self, session: AsyncSession) -> None:
        lib = Library(name="Lib", path="/media", type="music")
        session.add(lib)
        await session.flush()

        track = Track(
            media_type=MediaType.TRACK,
            title="Rated Track",
            size=128,
            checksum="rat456",
            mime_type="audio/mp3",
            file_path="/media/rated.mp3",
            library_id=lib.id,
        )
        session.add(track)
        await session.flush()

        rating = Rating(item_id=track.id, rating=5)
        session.add(rating)
        await session.commit()

        result = await session.get(Rating, rating.id)
        assert result is not None
        assert result.rating == 5

    async def test_create_playback_history(self, session: AsyncSession) -> None:
        lib = Library(name="Lib", path="/media", type="music")
        session.add(lib)
        await session.flush()

        track = Track(
            media_type=MediaType.TRACK,
            title="Played Track",
            size=1024,
            checksum="play789",
            mime_type="audio/flac",
            file_path="/media/played.flac",
            library_id=lib.id,
        )
        session.add(track)
        await session.flush()

        ph = PlaybackHistory(item_id=track.id, position=30.0, duration=240.0, completed=True)
        session.add(ph)
        await session.commit()

        result = await session.get(PlaybackHistory, ph.id)
        assert result is not None
        assert result.completed is True
        assert result.item.title == "Played Track"

    async def test_create_plugin(self, session: AsyncSession) -> None:
        plugin = Plugin(
            name="test-plugin",
            version="1.0.0",
            description="A test plugin",
            enabled=True,
            capabilities=["storage"],
        )
        session.add(plugin)
        await session.commit()

        result = await session.get(Plugin, plugin.id)
        assert result is not None
        assert result.name == "test-plugin"
        assert result.enabled is True

    async def test_album_artist_relationship(self, session: AsyncSession) -> None:
        from sqlalchemy import select

        artist = Artist(name="Relational Artist")
        session.add(artist)
        await session.flush()

        album1 = Album(name="Album 1", artist_id=artist.id, track_count=5)
        album2 = Album(name="Album 2", artist_id=artist.id, track_count=3)
        session.add_all([album1, album2])
        await session.commit()

        stmt = (
            select(Artist)
            .options(selectinload(Artist.albums))
            .where(Artist.id == artist.id)
        )
        result = await session.execute(stmt)
        artist_with_albums = result.scalar_one()
        assert artist_with_albums is not None
        assert len(artist_with_albums.albums) == 2

    async def test_track_relationships(self, session: AsyncSession) -> None:
        lib = Library(name="Lib", path="/media", type="music")
        session.add(lib)
        artist = Artist(name="Relational Artist")
        session.add(artist)
        await session.flush()
        album = Album(name="Relational Album", artist_id=artist.id, track_count=1)
        session.add(album)
        genre = Genre(name="Jazz")
        session.add(genre)
        await session.flush()

        track = Track(
            media_type=MediaType.TRACK,
            title="Relational Track",
            size=512,
            checksum="rel123",
            mime_type="audio/flac",
            file_path="/media/rel.flac",
            library_id=lib.id,
            artist_id=artist.id,
            album_id=album.id,
            genre_id=genre.id,
        )
        session.add(track)
        await session.commit()

        result = await session.get(Track, track.id)
        assert result is not None
        assert result.artist is not None
        assert result.artist.name == "Relational Artist"
        assert result.album is not None
        assert result.album.name == "Relational Album"
        assert result.genre is not None
        assert result.genre.name == "Jazz"

    async def test_cascade_delete_library(self, session: AsyncSession) -> None:
        lib = Library(name="Delete Test", path="/delete", type="music")
        session.add(lib)
        await session.flush()

        track = Track(
            media_type=MediaType.TRACK,
            title="Delete Track",
            size=100,
            checksum="del123",
            mime_type="audio/mp3",
            file_path="/media/del.mp3",
            library_id=lib.id,
        )
        session.add(track)
        await session.flush()

        await session.delete(lib)
        await session.commit()

        result = await session.get(Track, track.id)
        assert result is None

    async def test_model_exports(self) -> None:
        assert MediaItem is not None
        assert Track is not None
        assert Artist is not None
        assert Album is not None
        assert Genre is not None
        assert Library is not None
        assert Playlist is not None
        assert PlaylistItem is not None
        assert User is not None
        assert Favorite is not None
        assert Rating is not None
        assert PlaybackHistory is not None
        assert Plugin is not None
