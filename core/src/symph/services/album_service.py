from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from symph.database.models.album import Album
from symph.services.base import BaseCRUD


class AlbumService(BaseCRUD[Album]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Album, session)

    async def list_albums(
        self,
        skip: int = 0,
        limit: int = 50,
        sort_by: str = "name",
        sort_order: str = "asc",
        artist_id: str | None = None,
        search: str | None = None,
    ) -> tuple[list[Album], int]:
        from sqlalchemy import func as sa_func
        base = select(Album)
        count_base = select(Album)
        if artist_id:
            base = base.where(Album.artist_id == artist_id)
            count_base = count_base.where(Album.artist_id == artist_id)
        if search:
            pattern = f"%{search}%"
            base = base.where(Album.name.ilike(pattern))
            count_base = count_base.where(Album.name.ilike(pattern))
        order_col = getattr(Album, sort_by, Album.name)
        order_fn = order_col.asc if sort_order == "asc" else order_col.desc
        base = base.order_by(order_fn()).offset(skip).limit(limit)
        rows = list((await self.session.execute(base)).scalars().unique().all())
        total: int = (await self.session.execute(sa_func.count().select().select_from(count_base.subquery()))).scalar_one()
        return rows, total
