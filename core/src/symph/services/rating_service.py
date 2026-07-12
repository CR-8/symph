from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from symph.database.models.rating import Rating


class RatingService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def set_rating(self, user_id: uuid.UUID | None, item_id: uuid.UUID, rating: int) -> Rating:
        stmt = select(Rating).where(
            Rating.user_id == user_id,
            Rating.item_id == item_id,
        )
        result = await self.session.execute(stmt)
        existing = result.scalar_one_or_none()
        if existing:
            existing.rating = rating
            await self.session.commit()
            await self.session.refresh(existing)
            return existing
        obj = Rating(user_id=user_id, item_id=item_id, rating=rating)
        self.session.add(obj)
        await self.session.commit()
        await self.session.refresh(obj)
        return obj

    async def get_rating(self, user_id: uuid.UUID | None, item_id: uuid.UUID) -> Rating | None:
        stmt = select(Rating).where(
            Rating.user_id == user_id,
            Rating.item_id == item_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_item_average(self, item_id: uuid.UUID) -> float | None:
        stmt = select(func.avg(Rating.rating)).where(Rating.item_id == item_id)
        result = await self.session.execute(stmt)
        val = result.scalar_one()
        return float(val) if val else None
