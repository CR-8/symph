from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from symph.database.models.favorite import Favorite


class FavoriteService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def toggle(self, user_id: uuid.UUID | None, item_id: uuid.UUID) -> bool:
        stmt = select(Favorite).where(
            Favorite.user_id == user_id,
            Favorite.item_id == item_id,
        )
        result = await self.session.execute(stmt)
        existing = result.scalar_one_or_none()
        if existing:
            await self.session.delete(existing)
            await self.session.commit()
            return False
        fav = Favorite(user_id=user_id, item_id=item_id)
        self.session.add(fav)
        await self.session.commit()
        return True

    async def list_favorites(
        self,
        user_id: uuid.UUID | None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[Favorite], int]:
        stmt = select(Favorite).where(Favorite.user_id == user_id).order_by(Favorite.created_at.desc())
        count_stmt = select(func.count(Favorite.id)).where(Favorite.user_id == user_id)
        total: int = (await self.session.execute(count_stmt)).scalar_one()
        rows = list((await self.session.execute(stmt.offset(skip).limit(limit))).scalars().unique().all())
        return rows, total

    async def is_favorited(self, user_id: uuid.UUID | None, item_id: uuid.UUID) -> bool:
        stmt = select(Favorite).where(
            Favorite.user_id == user_id,
            Favorite.item_id == item_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none() is not None
