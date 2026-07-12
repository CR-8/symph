from __future__ import annotations

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from sqlalchemy.ext.asyncio import AsyncEngine

from symph.config.settings import SymphConfig
from symph.database.engine import create_engine, create_session_factory


class DatabaseSessionManager:
    def __init__(self) -> None:
        self._engine: AsyncEngine | None = None
        self._session_factory: async_sessionmaker[AsyncSession] | None = None

    def initialize(self, cfg: SymphConfig) -> None:
        self._engine = create_engine(cfg)
        self._session_factory = create_session_factory(self._engine)

    async def create_all(self) -> None:
        if self._engine is None:
            msg = "DatabaseSessionManager not initialized"
            raise RuntimeError(msg)
        from symph.database.base import Base
        async with self._engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def close(self) -> None:
        if self._engine is not None:
            await self._engine.dispose()
            self._engine = None
            self._session_factory = None

    @property
    def session_factory(self) -> async_sessionmaker[AsyncSession]:
        if self._session_factory is None:
            msg = "DatabaseSessionManager not initialized"
            raise RuntimeError(msg)
        return self._session_factory

    async def session(self) -> AsyncGenerator[AsyncSession, None]:
        async with self.session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise


db_manager = DatabaseSessionManager()
