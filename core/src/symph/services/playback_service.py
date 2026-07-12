from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from symph.database.models.playback import PlaybackHistory


class PlaybackService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def record(
        self,
        user_id: uuid.UUID | None,
        item_id: uuid.UUID,
        position: float | None = None,
        duration: float | None = None,
        completed: bool = False,
    ) -> PlaybackHistory:
        obj = PlaybackHistory(
            user_id=user_id,
            item_id=item_id,
            position=position,
            duration=duration,
            completed=completed,
        )
        self.session.add(obj)
        await self.session.commit()
        await self.session.refresh(obj)
        return obj

    async def list_history(
        self,
        user_id: uuid.UUID | None,
        skip: int = 0,
        limit: int = 50,
        item_id: uuid.UUID | None = None,
    ) -> tuple[list[PlaybackHistory], int]:
        stmt = select(PlaybackHistory).where(PlaybackHistory.user_id == user_id)
        count_stmt = select(func.count(PlaybackHistory.id)).where(PlaybackHistory.user_id == user_id)
        if item_id:
            stmt = stmt.where(PlaybackHistory.item_id == item_id)
            count_stmt = count_stmt.where(PlaybackHistory.item_id == item_id)
        stmt = stmt.order_by(PlaybackHistory.played_at.desc())
        total: int = (await self.session.execute(count_stmt)).scalar_one()
        rows = list((await self.session.execute(stmt.offset(skip).limit(limit))).scalars().unique().all())
        return rows, total
