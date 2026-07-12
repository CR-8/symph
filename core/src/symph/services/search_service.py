from __future__ import annotations

import uuid

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from symph.database.models.media_item import MediaItem, MediaType


class SearchService:
    def __init__(self, session: AsyncSession, engine: AsyncEngine | None = None) -> None:
        self.session = session
        self.engine = engine or session.get_bind()

    async def search(
        self,
        query: str,
        page: int = 1,
        page_size: int = 20,
        media_type: MediaType | None = None,
        library_id: uuid.UUID | None = None,
    ) -> tuple[list[MediaItem], int]:
        skip = (page - 1) * page_size
        pattern = f"%{query}%"
        base = select(MediaItem).where(MediaItem.title.ilike(pattern))
        count_base = select(func.count(MediaItem.id)).where(MediaItem.title.ilike(pattern))

        if media_type:
            base = base.where(MediaItem.media_type == media_type)
            count_base = count_base.where(MediaItem.media_type == media_type)
        if library_id:
            base = base.where(MediaItem.library_id == library_id)
            count_base = count_base.where(MediaItem.library_id == library_id)

        base = base.order_by(MediaItem.title.asc()).offset(skip).limit(page_size)
        total: int = (await self.session.execute(count_base)).scalar_one()
        rows = list((await self.session.execute(base)).scalars().unique().all())
        return rows, total

    async def search_fts(
        self,
        query: str,
        page: int = 1,
        page_size: int = 20,
        media_type: MediaType | None = None,
        library_id: uuid.UUID | None = None,
    ) -> tuple[list[MediaItem], int]:
        try:
            dialect = self.engine.dialect.name
            if dialect == "sqlite":
                return await self._search_fts5(query, page, page_size, media_type, library_id)
            elif dialect == "postgresql":
                return await self._search_tsvector(query, page, page_size, media_type, library_id)
            else:
                return await self.search(query, page, page_size, media_type, library_id)
        except Exception:
            return await self.search(query, page, page_size, media_type, library_id)

    async def _search_fts5(
        self,
        query: str,
        page: int = 1,
        page_size: int = 20,
        media_type: MediaType | None = None,
        library_id: uuid.UUID | None = None,
    ) -> tuple[list[MediaItem], int]:
        await self._ensure_fts5_table()
        skip = (page - 1) * page_size
        safe_query = query.replace("'", "''")
        fts_sql = """
            SELECT m.id FROM media_items_fts f
            JOIN media_items m ON m.id = f.rowid
            WHERE media_items_fts MATCH :q
        """
        params: dict[str, object] = {"q": safe_query}
        if media_type:
            fts_sql += " AND m.media_type = :media_type"
            params["media_type"] = media_type.value
        if library_id:
            fts_sql += " AND m.library_id = :library_id"
            params["library_id"] = library_id

        count_sql = f"SELECT COUNT(*) FROM ({fts_sql})"
        total_result = await self.session.execute(text(count_sql), params)
        total: int = total_result.scalar_one()

        fts_sql += " ORDER BY rank LIMIT :limit OFFSET :offset"
        params["limit"] = page_size
        params["offset"] = skip
        id_result = await self.session.execute(text(fts_sql), params)
        ids = [row[0] for row in id_result]

        if not ids:
            return [], total
        stmt = select(MediaItem).where(MediaItem.id.in_(ids))
        rows = list((await self.session.execute(stmt)).scalars().unique().all())
        return rows, total

    async def _search_tsvector(
        self,
        query: str,
        page: int = 1,
        page_size: int = 20,
        media_type: MediaType | None = None,
        library_id: uuid.UUID | None = None,
    ) -> tuple[list[MediaItem], int]:
        skip = (page - 1) * page_size
        safe_query = query.replace("'", "''")
        ts_query = f"plainto_tsquery('english', '{safe_query}')"
        ts_vector = "to_tsvector('english', coalesce(title, '') || ' ' || coalesce(description, ''))"
        base_sql = f"FROM media_items WHERE {ts_vector} @@ {ts_query}"
        params: dict[str, object] = {}
        if media_type:
            base_sql += " AND media_type = :media_type"
            params["media_type"] = media_type.value
        if library_id:
            base_sql += " AND library_id = :library_id"
            params["library_id"] = library_id

        count_sql = f"SELECT COUNT(*) {base_sql}"
        total_result = await self.session.execute(text(count_sql), params)
        total: int = total_result.scalar_one()

        sql = f"SELECT * {base_sql} ORDER BY ts_rank({ts_vector}, {ts_query}) DESC LIMIT :limit OFFSET :offset"
        params["limit"] = page_size
        params["offset"] = skip
        rows = list((await self.session.execute(text(sql), params)).scalars().unique().all())
        return rows, total

    async def _ensure_fts5_table(self) -> None:
        conn = await self.session.connection()
        await conn.execute(text("""
            CREATE VIRTUAL TABLE IF NOT EXISTS media_items_fts USING fts5(
                id UNINDEXED, title, description, content='media_items', content_rowid='rowid'
            )
        """))
        await conn.execute(text("""
            INSERT OR REPLACE INTO media_items_fts(rowid, title, description)
            SELECT rowid, title, description FROM media_items
            WHERE rowid NOT IN (SELECT rowid FROM media_items_fts)
        """))

    async def autocomplete(self, query: str, limit: int = 10) -> list[str]:
        pattern = f"{query}%"
        stmt = (
            select(MediaItem.title)
            .where(MediaItem.title.ilike(pattern))
            .distinct()
            .order_by(MediaItem.title.asc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return [row[0] for row in result]
