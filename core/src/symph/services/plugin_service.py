from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from symph.api.errors import NotFoundError, ConflictError
from symph.database.models.plugin import Plugin
from symph.services.base import BaseCRUD


class PluginService(BaseCRUD[Plugin]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Plugin, session)

    async def get_by_name(self, name: str) -> Plugin:
        stmt = select(Plugin).where(Plugin.name == name)
        result = await self.session.execute(stmt)
        obj = result.scalar_one_or_none()
        if obj is None:
            raise NotFoundError(f"Plugin {name} not found")
        return obj

    async def create_plugin(
        self,
        name: str,
        version: str,
        description: str | None = None,
        author: str | None = None,
        homepage: str | None = None,
        capabilities: list[str] | None = None,
        config: dict[str, Any] | None = None,
    ) -> Plugin:
        existing = await self._check_exists(name)
        if existing:
            raise ConflictError(f"Plugin {name} already exists")
        return await self.create(
            name=name,
            version=version,
            description=description,
            author=author,
            homepage=homepage,
            capabilities=capabilities,
            config=config,
        )

    async def update_config(self, name: str, config: dict[str, Any]) -> Plugin:
        plugin = await self.get_by_name(name)
        plugin.config = config
        await self.session.commit()
        await self.session.refresh(plugin)
        return plugin

    async def set_enabled(self, name: str, enabled: bool) -> Plugin:
        plugin = await self.get_by_name(name)
        plugin.enabled = enabled
        plugin.version = plugin.version
        await self.session.commit()
        await self.session.refresh(plugin)
        return plugin

    async def list_enabled(self) -> list[Plugin]:
        stmt = select(Plugin).where(Plugin.enabled).order_by(Plugin.name)
        rows = list((await self.session.execute(stmt)).scalars().all())
        return rows

    async def _check_exists(self, name: str) -> bool:
        stmt = select(Plugin).where(Plugin.name == name)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none() is not None
