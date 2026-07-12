from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from symph.api.errors import NotFoundError
from symph.database.models.media_item import MediaItem
from symph.database.models.playlist import Playlist, PlaylistItem
from symph.services.base import BaseCRUD


class PlaylistService(BaseCRUD[Playlist]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Playlist, session)

    async def list_playlists(
        self,
        skip: int = 0,
        limit: int = 50,
        owner_id: uuid.UUID | None = None,
    ) -> tuple[list[Playlist], int]:
        filters = {}
        if owner_id:
            filters["owner_id"] = owner_id
        return await self.list_all(skip=skip, limit=limit, sort_by="name", sort_order="asc", filters=filters)

    async def add_item(self, playlist_id: uuid.UUID, item_id: uuid.UUID, position: int | None = None) -> PlaylistItem:
        playlist = await self.get(playlist_id)

        item = await self.session.get(MediaItem, item_id)
        if item is None:
            msg = "Media item not found"
            raise NotFoundError(msg)

        if position is None:
            result = await self.session.execute(
                select(func.max(PlaylistItem.position)).where(PlaylistItem.playlist_id == playlist_id)
            )
            max_pos = result.scalar_one()
            position = (max_pos or 0) + 1

        pl_item = PlaylistItem(playlist_id=playlist_id, item_id=item_id, position=position)
        self.session.add(pl_item)

        playlist.track_count = await self._count_items(playlist_id)
        await self.session.commit()
        await self.session.refresh(pl_item)
        return pl_item

    async def remove_item(self, playlist_id: uuid.UUID, item_id: uuid.UUID) -> None:
        playlist = await self.get(playlist_id)
        stmt = select(PlaylistItem).where(
            PlaylistItem.playlist_id == playlist_id,
            PlaylistItem.item_id == item_id,
        )
        result = await self.session.execute(stmt)
        pl_item = result.scalar_one_or_none()
        if pl_item is None:
            msg = "Item not in playlist"
            raise NotFoundError(msg)
        await self.session.delete(pl_item)
        playlist.track_count = await self._count_items(playlist_id)
        await self.session.commit()

    async def reorder_items(self, playlist_id: uuid.UUID, item_ids: list[uuid.UUID]) -> list[PlaylistItem]:
        await self.get(playlist_id)
        existing = list(
            (await self.session.execute(
                select(PlaylistItem).where(PlaylistItem.playlist_id == playlist_id).order_by(PlaylistItem.position)
            )).scalars().all()
        )
        existing_map = {pi.item_id: pi for pi in existing}

        for position, item_id in enumerate(item_ids):
            pi = existing_map.get(item_id)
            if pi:
                pi.position = position
            else:
                msg = f"Item {item_id} not in playlist"
                raise NotFoundError(msg)

        await self.session.commit()
        refreshed = list(
            (await self.session.execute(
                select(PlaylistItem).where(PlaylistItem.playlist_id == playlist_id).order_by(PlaylistItem.position)
            )).scalars().all()
        )
        return refreshed

    async def _count_items(self, playlist_id: uuid.UUID) -> int:
        result = await self.session.execute(
            select(func.count(PlaylistItem.id)).where(PlaylistItem.playlist_id == playlist_id)
        )
        return result.scalar_one()

    async def get_items(self, playlist_id: uuid.UUID) -> list[PlaylistItem]:
        stmt = (
            select(PlaylistItem)
            .where(PlaylistItem.playlist_id == playlist_id)
            .order_by(PlaylistItem.position)
        )
        rows = list((await self.session.execute(stmt)).scalars().all())
        return rows
