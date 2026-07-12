from __future__ import annotations

from typing import Any

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from symph.database.models.media_item import MediaItem
from symph.database.models.library import Library


class StorageAdminService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_total_size(self) -> int:
        result = await self.session.execute(select(func.coalesce(func.sum(MediaItem.size), 0)))
        return result.scalar_one()

    async def get_item_count(self) -> int:
        result = await self.session.execute(select(func.count(MediaItem.id)))
        return result.scalar_one()

    async def get_tier_distribution(self) -> list[dict[str, Any]]:
        stmt = (
            select(MediaItem.storage_tier, func.count(MediaItem.id), func.sum(MediaItem.size))
            .group_by(MediaItem.storage_tier)
        )
        rows = list((await self.session.execute(stmt)).all())
        return [
            {
                "tier": row[0],
                "count": row[1],
                "total_size": row[2] or 0,
            }
            for row in rows
        ]

    async def get_library_count(self) -> int:
        result = await self.session.execute(select(func.count(Library.id)))
        return result.scalar_one()
