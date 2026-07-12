from __future__ import annotations

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from symph.database.base import Base
from symph.database.models.artist import Artist
from symph.database.models.media_item import MediaItem, MediaType
from symph.services.album_service import AlbumService
from symph.services.artist_service import ArtistService
from symph.services.favorite_service import FavoriteService
from symph.services.item_service import ItemService
from symph.services.library_service import LibraryService
from symph.services.playback_service import PlaybackService
from symph.services.playlist_service import PlaylistService
from symph.services.rating_service import RatingService
from symph.services.search_service import SearchService


@pytest.fixture
async def session():
    engine = create_async_engine("sqlite+aiosqlite://", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as s:
        yield s
    await engine.dispose()


@pytest.fixture
def lib_id() -> uuid.UUID:
    return uuid.uuid4()


class TestLibraryService:
    async def test_create_and_get(self, session: AsyncSession) -> None:
        svc = LibraryService(session)
        lib = await svc.create_library(name="Test", path="/test")
        assert lib.name == "Test"
        fetched = await svc.get(lib.id)
        assert fetched.name == "Test"

    async def test_get_not_found(self, session: AsyncSession) -> None:
        from symph.api.errors import NotFoundError
        svc = LibraryService(session)
        with pytest.raises(NotFoundError):
            await svc.get(uuid.uuid4())

    async def test_list(self, session: AsyncSession) -> None:
        svc = LibraryService(session)
        await svc.create_library(name="A", path="/a")
        await svc.create_library(name="B", path="/b")
        items, total = await svc.list_libraries()
        assert total == 2

    async def test_update(self, session: AsyncSession) -> None:
        svc = LibraryService(session)
        lib = await svc.create_library(name="Old", path="/old")
        updated = await svc.update_library(lib.id, name="New")
        assert updated.name == "New"

    async def test_delete(self, session: AsyncSession) -> None:
        svc = LibraryService(session)
        lib = await svc.create_library(name="Delete", path="/del")
        await svc.delete_library(lib.id)
        from symph.api.errors import NotFoundError
        with pytest.raises(NotFoundError):
            await svc.get(lib.id)


class TestItemService:
    async def test_list_items_returns_paginated(self, session: AsyncSession, lib_id: uuid.UUID) -> None:
        svc = ItemService(session)
        for i in range(5):
            session.add(MediaItem(
                id=uuid.uuid4(), media_type=MediaType.TRACK,
                title=f"Song {i}", size=1000, checksum=f"c{i}",
                mime_type="audio/mpeg", file_path=f"/path/{i}.mp3",
                library_id=lib_id,
            ))
        await session.flush()
        items, total = await svc.list_items(limit=3)
        assert len(items) == 3
        assert total == 5

    async def test_list_items_filter_by_type(self, session: AsyncSession, lib_id: uuid.UUID) -> None:
        svc = ItemService(session)
        session.add(MediaItem(
            id=uuid.uuid4(), media_type=MediaType.TRACK,
            title="Track", size=100, checksum="a",
            mime_type="audio/mpeg", file_path="/a.mp3",
            library_id=lib_id,
        ))
        session.add(MediaItem(
            id=uuid.uuid4(), media_type=MediaType.IMAGE,
            title="Image", size=200, checksum="b",
            mime_type="image/jpeg", file_path="/b.jpg",
            library_id=lib_id,
        ))
        await session.flush()
        items, total = await svc.list_items(media_type=MediaType.IMAGE)
        assert total == 1
        assert items[0].title == "Image"


class TestArtistService:
    async def test_crud(self, session: AsyncSession) -> None:
        svc = ArtistService(session)
        artist = await svc.create(name="Test Artist")
        assert artist.name == "Test Artist"
        fetched = await svc.get(artist.id)
        assert fetched.id == artist.id
        updated = await svc.update(artist.id, name="Updated")
        assert updated.name == "Updated"
        await svc.delete(artist.id)
        from symph.api.errors import NotFoundError
        with pytest.raises(NotFoundError):
            await svc.get(artist.id)


class TestAlbumService:
    async def test_create_with_artist(self, session: AsyncSession) -> None:
        artist = Artist(name="Artist")
        session.add(artist)
        await session.flush()
        svc = AlbumService(session)
        album = await svc.create(name="Album", artist_id=artist.id)
        assert album.name == "Album"
        assert album.artist_id == artist.id


class TestPlaylistService:
    async def test_create_and_add_item(self, session: AsyncSession, lib_id: uuid.UUID) -> None:
        svc = PlaylistService(session)
        pl = await svc.create(name="My List")
        assert pl.name == "My List"

        item = MediaItem(
            id=uuid.uuid4(), media_type=MediaType.TRACK,
            title="Song", size=100, checksum="c",
            mime_type="audio/mpeg", file_path="/s.mp3",
            library_id=lib_id,
        )
        session.add(item)
        await session.flush()

        pl_item = await svc.add_item(pl.id, item.id)
        assert pl_item.item_id == item.id
        assert pl_item.position == 1

    async def test_remove_item(self, session: AsyncSession, lib_id: uuid.UUID) -> None:
        svc = PlaylistService(session)
        pl = await svc.create(name="Test")
        item = MediaItem(
            id=uuid.uuid4(), media_type=MediaType.TRACK,
            title="Song", size=100, checksum="c",
            mime_type="audio/mpeg", file_path="/s.mp3",
            library_id=lib_id,
        )
        session.add(item)
        await session.flush()
        await svc.add_item(pl.id, item.id)
        await svc.remove_item(pl.id, item.id)
        items = await svc.get_items(pl.id)
        assert len(items) == 0


class TestFavoriteService:
    async def test_toggle(self, session: AsyncSession, lib_id: uuid.UUID) -> None:
        svc = FavoriteService(session)
        item = MediaItem(
            id=uuid.uuid4(), media_type=MediaType.TRACK,
            title="Fav", size=100, checksum="f",
            mime_type="audio/mpeg", file_path="/f.mp3",
            library_id=lib_id,
        )
        session.add(item)
        await session.flush()

        result = await svc.toggle(user_id=None, item_id=item.id)
        assert result is True
        assert await svc.is_favorited(user_id=None, item_id=item.id) is True
        result = await svc.toggle(user_id=None, item_id=item.id)
        assert result is False


class TestRatingService:
    async def test_set_and_get(self, session: AsyncSession, lib_id: uuid.UUID) -> None:
        svc = RatingService(session)
        item = MediaItem(
            id=uuid.uuid4(), media_type=MediaType.TRACK,
            title="Rate", size=100, checksum="r",
            mime_type="audio/mpeg", file_path="/r.mp3",
            library_id=lib_id,
        )
        session.add(item)
        await session.flush()

        rating = await svc.set_rating(user_id=None, item_id=item.id, rating=4)
        assert rating.rating == 4
        fetched = await svc.get_rating(user_id=None, item_id=item.id)
        assert fetched is not None and fetched.rating == 4
        avg = await svc.get_item_average(item.id)
        assert avg == 4.0


class TestPlaybackService:
    async def test_record_and_list(self, session: AsyncSession, lib_id: uuid.UUID) -> None:
        svc = PlaybackService(session)
        item = MediaItem(
            id=uuid.uuid4(), media_type=MediaType.TRACK,
            title="Play", size=100, checksum="p",
            mime_type="audio/mpeg", file_path="/p.mp3",
            library_id=lib_id,
        )
        session.add(item)
        await session.flush()

        pb = await svc.record(user_id=None, item_id=item.id, position=30.0, completed=False)
        assert pb.item_id == item.id
        items, total = await svc.list_history(user_id=None)
        assert total == 1


class TestSearchService:
    async def test_search_basic(self, session: AsyncSession, lib_id: uuid.UUID) -> None:
        svc = SearchService(session)
        session.add(MediaItem(
            id=uuid.uuid4(), media_type=MediaType.TRACK,
            title="Hello World", size=100, checksum="s",
            mime_type="audio/mpeg", file_path="/h.mp3",
            library_id=lib_id,
        ))
        session.add(MediaItem(
            id=uuid.uuid4(), media_type=MediaType.VIDEO,
            title="Goodbye World", size=200, checksum="t",
            mime_type="video/mp4", file_path="/g.mp4",
            library_id=lib_id,
        ))
        await session.flush()

        items, total = await svc.search("Hello")
        assert total == 1
        assert items[0].title == "Hello World"

    async def test_autocomplete(self, session: AsyncSession, lib_id: uuid.UUID) -> None:
        svc = SearchService(session)
        session.add(MediaItem(
            id=uuid.uuid4(), media_type=MediaType.TRACK,
            title="Bohemian Rhapsody", size=100, checksum="a",
            mime_type="audio/mpeg", file_path="/b.mp3",
            library_id=lib_id,
        ))
        await session.flush()

        suggestions = await svc.autocomplete("Bo")
        assert len(suggestions) >= 1
        assert "Bohemian Rhapsody" in suggestions
