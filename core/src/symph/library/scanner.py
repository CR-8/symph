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
    def __init__(self) -> None:
        self._file_scanner = FileScanner(media_parser=MediaParser())
        self._progress_callbacks: list[Any] = []

    def on_progress(self, callback: Any) -> None:
        self._progress_callbacks.append(callback)

    async def scan_library(self, library_id: str) -> LibraryScanProgress:
        async with db_manager.session_factory() as session:
            lib = await session.get(Library, uuid.UUID(library_id))
            if lib is None:
                msg = f"Library {library_id} not found"
                raise ValueError(msg)

            lib_path = Path(lib.path).expanduser().resolve()
            if not lib_path.is_dir():
                msg = f"Library path {lib_path} does not exist"
                raise FileNotFoundError(msg)

            scan_result = await self._file_scanner.scan_directory(lib_path, library_id)

            progress = LibraryScanProgress(
                library_id=library_id,
                library_name=lib.name,
                total_files=scan_result.files_scanned,
                phase="persisting",
            )

            for file_result in scan_result.results:
                progress.scanned += 1
                if file_result.error:
                    progress.errors += 1
                    continue

                if file_result.parsed is None:
                    continue

                existing = await self._find_existing(session, file_result.full_hash)
                if existing is not None:
                    progress.updated += 1
                    await self._update_item(session, existing, file_result.parsed)
                else:
                    progress.added += 1
                    await self._create_item(session, lib, file_result.parsed)

                await self._notify_progress(progress)

            lib.last_scanned_at = datetime.now(timezone.utc)
            await session.commit()

            progress.phase = "complete"
            await self._notify_progress(progress)
            return progress

    async def _find_existing(self, session: AsyncSession, checksum: str) -> MediaItem | None:
        stmt = select(MediaItem).where(MediaItem.checksum == checksum)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def _create_item(
        self,
        session: AsyncSession,
        library: Library,
        parsed: ParsedMedia,
    ) -> MediaItem:
        item = Track(
            media_type=MediaType.TRACK,
            title=parsed.title,
            size=parsed.size,
            checksum="",
            mime_type=parsed.mime_type,
            file_path="",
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
    ) -> None:
        item.title = parsed.title
        item.duration = parsed.duration
        item.size = parsed.size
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
