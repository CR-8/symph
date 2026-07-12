from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from symph.database.models.artist import Artist
from symph.services.base import BaseCRUD


class ArtistService(BaseCRUD[Artist]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Artist, session)

    async def list_artists(
        self,
        skip: int = 0,
        limit: int = 50,
        sort_by: str = "name",
        sort_order: str = "asc",
        search: str | None = None,
    ) -> tuple[list[Artist], int]:
        filters: dict[str, object] = {}
        if search:
            stmt = select(Artist).where(Artist.name.ilike(f"%{search}%"))
            count_base = select(Artist).where(Artist.name.ilike(f"%{search}%"))
            order_col = getattr(Artist, sort_by, Artist.name)
            order_fn = order_col.asc if sort_order == "asc" else order_col.desc
            stmt = stmt.order_by(order_fn()).offset(skip).limit(limit)
            rows = list((await self.session.execute(stmt)).scalars().unique().all())
            from sqlalchemy import func as sa_func
            total: int = (await self.session.execute(sa_func.count().select().select_from(count_base.subquery()))).scalar_one()
            return rows, total
        return await self.list_all(skip=skip, limit=limit, sort_by=sort_by, sort_order=sort_order, filters=filters)
