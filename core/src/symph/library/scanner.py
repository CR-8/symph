from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from symph.database.models import Library, MediaItem, MediaType, Track
from symph.database.session import db_manager
from symph.events.bus import IEventBus, event_bus_manager
from symph.events.types import EVENT_TYPES, event
from symph.media.hasher import ContentHasher
from symph.media.parser import MediaParser, ParsedMedia
from symph.media.scanner import Scanner as FileScanner


@dataclass
class LibraryScanProgress:
    library_id: str
    library_name: str
    total_files: int
    scanned: int = 0
    added: int = 0
    updated: int = 0
    errors: int = 0
    phase: str = "scanning"


class LibraryScanner:
    def __init__(self, event_bus: IEventBus | None = None) -> None:
        self._file_scanner = FileScanner(media_parser=MediaParser())
        self._hasher = ContentHasher()
        self._progress_callbacks: list[Any] = []
        self._event_bus = event_bus

    def on_progress(self, callback: Any) -> None:
        self._progress_callbacks.append(callback)

    def _get_bus(self) -> IEventBus | None:
        if self._event_bus is not None:
            return self._event_bus
        try:
            return event_bus_manager.bus
        except RuntimeError:
            return None

    async def scan_all_libraries(self) -> list[LibraryScanProgress]:
        results: list[LibraryScanProgress] = []
        async with db_manager.session_factory() as session:
            stmt = select(Library)
            libs = await session.execute(stmt)
            for lib in libs.scalars().all():
                results.append(await self.scan_library(str(lib.id)))
        return results

    async def scan_library(self, library_id: str) -> LibraryScanProgress:
        bus = self._get_bus()
        async with db_manager.session_factory() as session:
            lib = await session.get(Library, uuid.UUID(library_id))
            if lib is None:
                msg = f"Library {library_id} not found"
                raise ValueError(msg)

            lib_path = Path(lib.path).expanduser().resolve()
            if not lib_path.is_dir():
                msg = f"Library path {lib_path} does not exist"
                raise FileNotFoundError(msg)

            if bus:
                await bus.publish(event(
                    EVENT_TYPES.LibraryScanStarted,
                    source="library_scanner",
                    data={"library_id": library_id, "library_name": lib.name, "path": str(lib_path)},
                ))

            existing_map = await self._build_existing_map(session, library_id)
            file_results = await self._file_scanner.scan_directory(lib_path, library_id)

            progress = LibraryScanProgress(
                library_id=library_id,
                library_name=lib.name,
                total_files=file_results.files_scanned,
                phase="persisting",
            )

            for file_result in file_results.results:
                progress.scanned += 1
                if file_result.error:
                    progress.errors += 1
                    if bus:
                        await bus.publish(event(
                            EVENT_TYPES.MediaItemScanned,
                            source="library_scanner",
                            data={"path": str(file_result.path), "error": file_result.error},
                        ))
                    continue

                if file_result.parsed is None:
                    continue

                rel_path = str(file_result.path.relative_to(lib_path))
                file_size = file_result.parsed.size
                checksum = file_result.full_hash
                fast_hash = file_result.fast_hash

                existing = existing_map.get(rel_path)
                if existing is not None and existing.fast_hash == fast_hash:
                    progress.scanned += 1
                    continue

                if existing is not None:
                    progress.updated += 1
                    await self._update_item(session, existing.item, file_result.parsed, rel_path, checksum)
                    if bus:
                        await bus.publish(event(
                            EVENT_TYPES.MediaItemUpdated,
                            source="library_scanner",
                            data={"library_id": library_id, "path": rel_path, "checksum": checksum},
                        ))
                else:
                    progress.added += 1
                    await self._create_item(session, lib, file_result.parsed, rel_path, checksum)
                    if bus:
                        await bus.publish(event(
                            EVENT_TYPES.MediaItemAdded,
                            source="library_scanner",
                            data={"library_id": library_id, "path": rel_path, "checksum": checksum},
                        ))

                if bus:
                    await bus.publish(event(
                        EVENT_TYPES.LibraryScanProgress,
                        source="library_scanner",
                        data={
                            "library_id": library_id,
                            "library_name": lib.name,
                            "scanned": progress.scanned,
                            "total": progress.total_files,
                            "added": progress.added,
                            "updated": progress.updated,
                            "errors": progress.errors,
                        },
                    ))

                await self._notify_progress(progress)

            lib.last_scanned_at = datetime.now(timezone.utc)
            lib.item_count = progress.added + progress.updated
            await session.commit()

            progress.phase = "complete"
            await self._notify_progress(progress)

            if bus:
                await bus.publish(event(
                    EVENT_TYPES.LibraryScanCompleted,
                    source="library_scanner",
                    data={
                        "library_id": library_id,
                        "library_name": lib.name,
                        "scanned": progress.scanned,
                        "added": progress.added,
                        "updated": progress.updated,
                        "errors": progress.errors,
                    },
                ))

            return progress

    async def _build_existing_map(self, session: AsyncSession, library_id: str) -> dict[str, Any]:
        stmt = select(MediaItem).where(MediaItem.library_id == uuid.UUID(library_id))
        result = await session.execute(stmt)
        mapping: dict[str, Any] = {}
        for item in result.scalars().all():
            if item.file_path:
                fast_hash = item.checksum[:16] if item.checksum else ""
                mapping[item.file_path] = type("_Existing", (), {"item": item, "fast_hash": fast_hash})()
        return mapping

    async def _find_existing(self, session: AsyncSession, checksum: str) -> MediaItem | None:
        stmt = select(MediaItem).where(MediaItem.checksum == checksum)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def _create_item(
        self,
        session: AsyncSession,
        library: Library,
        parsed: ParsedMedia,
        file_path: str,
        checksum: str,
    ) -> MediaItem:
        item = Track(
            media_type=MediaType.TRACK,
            title=parsed.title,
            size=parsed.size,
            checksum=checksum,
            mime_type=parsed.mime_type,
            file_path=file_path,
            library_id=library.id,
            duration=parsed.duration,
            bitrate=parsed.bitrate,
            sample_rate=parsed.sample_rate,
            track_number=parsed.track_number,
            disc_number=parsed.disc_number,
            year=parsed.year,
            isrc=parsed.isrc,
            mb_track_id=parsed.mb_track_id,
        )
        session.add(item)
        return item

    async def _update_item(
        self,
        session: AsyncSession,
        item: MediaItem,
        parsed: ParsedMedia,
        file_path: str,
        checksum: str,
    ) -> None:
        item.title = parsed.title
        item.duration = parsed.duration
        item.size = parsed.size
        item.file_path = file_path
        item.checksum = checksum
        if isinstance(item, Track):
            item.bitrate = parsed.bitrate
            item.sample_rate = parsed.sample_rate
            item.track_number = parsed.track_number
            item.disc_number = parsed.disc_number
            item.year = parsed.year
            item.isrc = parsed.isrc

    async def _notify_progress(self, progress: LibraryScanProgress) -> None:
        for cb in self._progress_callbacks:
            try:
                cb(progress)
            except Exception:
                pass
