from __future__ import annotations

import uuid
from typing import Any, Generic, TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import Select

from symph.api.errors import NotFoundError

ModelT = TypeVar("ModelT")


class BaseCRUD(Generic[ModelT]):
    def __init__(self, model: type[ModelT], session: AsyncSession) -> None:
        self.model = model
        self.session = session

    async def get(self, id: uuid.UUID) -> ModelT:
        obj = await self.session.get(self.model, id)
        if obj is None:
            msg = f"{self.model.__name__} not found"
            raise NotFoundError(msg)
        return obj

    async def list_all(
        self,
        *,
        skip: int = 0,
        limit: int = 50,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        filters: dict[str, Any] | None = None,
    ) -> tuple[list[ModelT], int]:
        base = select(self.model)
        count_base: Select[tuple[ModelT]] = select(self.model)

        if filters:
            for key, value in filters.items():
                if value is not None:
                    column = getattr(self.model, key, None)
                    if column is not None:
                        base = base.where(column == value)
                        count_base = count_base.where(column == value)

        total = await self._count(count_base)

        order_col = getattr(self.model, sort_by, None)
        if order_col is not None:
            order_fn = order_col.asc if sort_order == "asc" else order_col.desc
            base = base.order_by(order_fn())

        base = base.offset(skip).limit(limit)
        rows = list((await self.session.execute(base)).scalars().unique().all())
        return rows, total

    async def create(self, **kwargs: Any) -> ModelT:
        obj = self.model(**kwargs)
        self.session.add(obj)
        await self.session.commit()
        await self.session.refresh(obj)
        return obj

    async def update(self, id: uuid.UUID, **kwargs: Any) -> ModelT:
        obj = await self.get(id)
        for key, value in kwargs.items():
            if value is not None:
                setattr(obj, key, value)
        await self.session.commit()
        await self.session.refresh(obj)
        return obj

    async def delete(self, id: uuid.UUID) -> None:
        obj = await self.get(id)
        await self.session.delete(obj)
        await self.session.commit()

    async def _count(self, stmt: Select[tuple[ModelT]]) -> int:
        from sqlalchemy import func as sa_func
        result = await self.session.execute(sa_func.count().select().select_from(stmt.subquery()))
        return result.scalar_one()
