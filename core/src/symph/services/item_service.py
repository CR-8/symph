from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from symph.database.models.media_item import MediaItem, MediaType, Track
from symph.services.base import BaseCRUD


class ItemService(BaseCRUD[MediaItem]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(MediaItem, session)

    async def list_items(
        self,
        skip: int = 0,
        limit: int = 50,
        media_type: MediaType | None = None,
        library_id: uuid.UUID | None = None,
        artist_id: uuid.UUID | None = None,
        album_id: uuid.UUID | None = None,
        genre_id: uuid.UUID | None = None,
        search: str | None = None,
        sort_by: str = "title",
        sort_order: str = "asc",
    ) -> tuple[list[MediaItem], int]:
        base = select(MediaItem)
        count_base = select(func.count(MediaItem.id))

        if media_type:
            base = base.where(MediaItem.media_type == media_type)
            count_base = count_base.where(MediaItem.media_type == media_type)
        if library_id:
            base = base.where(MediaItem.library_id == library_id)
            count_base = count_base.where(MediaItem.library_id == library_id)
        if artist_id:
            base = base.join(Track, Track.id == MediaItem.id).where(Track.artist_id == artist_id)
            count_base = count_base.join(Track, Track.id == MediaItem.id).where(Track.artist_id == artist_id)
        if album_id:
            base = base.join(Track, Track.id == MediaItem.id).where(Track.album_id == album_id)
            count_base = count_base.join(Track, Track.id == MediaItem.id).where(Track.album_id == album_id)
        if genre_id:
            base = base.join(Track, Track.id == MediaItem.id).where(Track.genre_id == genre_id)
            count_base = count_base.join(Track, Track.id == MediaItem.id).where(Track.genre_id == genre_id)
        if search:
            pattern = f"%{search}%"
            condition = MediaItem.title.ilike(pattern)
            base = base.where(condition)
            count_base = count_base.where(condition)

        total_result = await self.session.execute(count_base)
        total: int = total_result.scalar_one()

        order_col = getattr(MediaItem, sort_by, MediaItem.title)
        order_fn = order_col.asc if sort_order == "asc" else order_col.desc
        base = base.order_by(order_fn()).offset(skip).limit(limit)

        rows = list((await self.session.execute(base)).scalars().unique().all())
        return rows, total

    async def get_track_with_relations(self, id: uuid.UUID) -> Track:
        from symph.api.errors import NotFoundError
        stmt = (
            select(Track)
            .where(Track.id == id)
            .options(joinedload(Track.artist), joinedload(Track.album), joinedload(Track.genre))
        )
        result = await self.session.execute(stmt)
        track = result.unique().scalar_one_or_none()
        if track is None:
            msg = "Track not found"
            raise NotFoundError(msg)
        return track
