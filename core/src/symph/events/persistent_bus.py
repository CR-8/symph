from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, JSON, String, select
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from symph.database.base import Base
from symph.database.session import db_manager
from symph.events.bus import EventBus, IEventBus
from symph.events.types import SymphEvent, EventHandler


class EventLog(Base):
    __tablename__ = "event_log"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    event_type: Mapped[str] = mapped_column(String(255))
    source: Mapped[str] = mapped_column(String(255))
    data: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class PersistentEventBus(IEventBus):
    def __init__(self, bus: EventBus) -> None:
        self._bus = bus

    async def publish(self, event: SymphEvent) -> None:
        await self._bus.publish(event)
        async with db_manager.session_factory() as session:
            log = EventLog(
                id=uuid.UUID(event.id),
                event_type=event.type,
                source=event.source,
                data=event.data,
                timestamp=event.timestamp,
            )
            session.add(log)
            await session.commit()

    def subscribe(self, event_type: str, handler: EventHandler) -> None:
        self._bus.subscribe(event_type, handler)

    def unsubscribe(self, event_type: str, handler: EventHandler) -> None:
        self._bus.unsubscribe(event_type, handler)

    async def get_history(self, limit: int = 100) -> list[SymphEvent]:
        bus_events = await self._bus.get_history(limit=limit)

        async with db_manager.session_factory() as session:
            stmt = (
                select(EventLog)
                .order_by(EventLog.timestamp.desc())
                .limit(limit)
            )
            result = await session.execute(stmt)
            db_logs = list(result.scalars().all())

        seen_ids = {ev.id for ev in bus_events}
        combined = list(bus_events)

        for log in db_logs:
            log_id = str(log.id)
            if log_id not in seen_ids:
                combined.append(
                    SymphEvent(
                        id=log_id,
                        timestamp=log.timestamp,
                        source=log.source,
                        type=log.event_type,
                        data=log.data,
                    )
                )
                seen_ids.add(log_id)

        combined.sort(key=lambda e: e.timestamp, reverse=True)
        return combined[:limit]

    async def replay_events(self, limit: int = 100) -> None:
        async with db_manager.session_factory() as session:
            stmt = (
                select(EventLog)
                .order_by(EventLog.timestamp.asc())
                .limit(limit)
            )
            result = await session.execute(stmt)
            db_logs = list(result.scalars().all())

        for log in db_logs:
            ev = SymphEvent(
                id=str(log.id),
                timestamp=log.timestamp,
                source=log.source,
                type=log.event_type,
                data=log.data,
            )
            await self._bus.publish(ev)
