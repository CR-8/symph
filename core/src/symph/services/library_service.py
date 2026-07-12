from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from symph.database.models.library import Library
from symph.services.base import BaseCRUD


class LibraryService(BaseCRUD[Library]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Library, session)

    async def get_by_name(self, name: str) -> Library | None:
        from sqlalchemy import select
        stmt = select(Library).where(Library.name == name)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_libraries(
        self,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[Library], int]:
        return await self.list_all(skip=skip, limit=limit, sort_by="name", sort_order="asc")

    async def create_library(
        self,
        name: str,
        path: str,
        type: str = "music",
    ) -> Library:
        from symph.api.errors import ConflictError
        existing = await self.get_by_name(name)
        if existing:
            msg = f"Library '{name}' already exists"
            raise ConflictError(msg)
        return await self.create(name=name, path=path, type=type)

    async def update_library(
        self,
        id: uuid.UUID,
        name: str | None = None,
        path: str | None = None,
        type: str | None = None,
        enabled: bool | None = None,
    ) -> Library:
        return await self.update(id, name=name, path=path, type=type, enabled=enabled)

    async def delete_library(self, id: uuid.UUID) -> None:
        await self.delete(id)
