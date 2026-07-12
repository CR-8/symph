from __future__ import annotations

import asyncio
import os
import uuid
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from symph.api.errors import NotFoundError
from symph.config.settings import SymphConfig
from symph.database.models.media_item import MediaItem
from symph.streaming.transcoder import (
    TRANSCODE_FORMATS,
    needs_transcoding,
    transcode_file,
)


class StreamingService:
    def __init__(self, session: AsyncSession, cfg: SymphConfig) -> None:
        self.session = session
        self.cfg = cfg
        self._semaphore: asyncio.Semaphore | None = None

    @property
    def semaphore(self) -> asyncio.Semaphore:
        if self._semaphore is None:
            limit = self.cfg.streaming.max_concurrent_streams
            self._semaphore = asyncio.Semaphore(limit)
        return self._semaphore

    async def get_item(self, item_id: uuid.UUID) -> MediaItem:
        obj = await self.session.get(MediaItem, item_id)
        if obj is None:
            raise NotFoundError("Media item not found")
        return obj

    async def resolve_stream(self, item_id: uuid.UUID, target_format: str | None = None) -> StreamResult:
        item = await self.get_item(item_id)

        if not os.path.isfile(item.file_path):
            raise NotFoundError("Media file not found on disk")

        file_size = os.path.getsize(item.file_path)
        mime_type = item.mime_type

        if target_format and needs_transcoding(item.mime_type, target_format):
            async with self.semaphore:
                cache_dir = Path(self.cfg.streaming.cache_dir)
                output = await transcode_file(
                    input_path=item.file_path,
                    target_format=target_format,
                    cache_dir=cache_dir,
                    ffmpeg_path=self.cfg.streaming.ffmpeg_path,
                    bitrate=self.cfg.streaming.transcode_bitrate,
                )
            mime_type = TRANSCODE_FORMATS[target_format]
            file_size = output.stat().st_size
            file_path = str(output)
        else:
            file_path = item.file_path

        return StreamResult(
            file_path=file_path,
            mime_type=mime_type,
            file_size=file_size,
            item=item,
        )

    async def resolve_download(self, item_id: uuid.UUID) -> StreamResult:
        item = await self.get_item(item_id)

        if not os.path.isfile(item.file_path):
            raise NotFoundError("Media file not found on disk")

        file_size = os.path.getsize(item.file_path)
        return StreamResult(
            file_path=item.file_path,
            mime_type=item.mime_type,
            file_size=file_size,
            item=item,
        )


class StreamResult:
    def __init__(
        self,
        file_path: str,
        mime_type: str,
        file_size: int,
        item: MediaItem,
    ) -> None:
        self.file_path = file_path
        self.mime_type = mime_type
        self.file_size = file_size
        self.title = item.title
