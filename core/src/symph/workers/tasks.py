from __future__ import annotations

import logging
from typing import Any

from symph.workers import Task

_logger = logging.getLogger(__name__)


async def scan_library(task: Task) -> dict[str, Any]:
    payload = task.payload
    library_id = payload.get("library_id")
    _logger.info("Scanning library %s", library_id)
    return {"library_id": library_id, "status": "completed"}


async def scan_file(task: Task) -> dict[str, Any]:
    path = task.payload.get("path")
    _logger.info("Scanning file %s", path)
    return {"path": path, "status": "completed"}


async def transcode_file(task: Task) -> dict[str, Any]:
    item_id = task.payload.get("item_id")
    target_format = task.payload.get("format", "mp3")
    _logger.info("Transcoding item %s to %s", item_id, target_format)
    return {"item_id": item_id, "format": target_format, "status": "completed"}


BUILTIN_TASK_HANDLERS: dict[str, Any] = {
    "scan.library": scan_library,
    "scan.file": scan_file,
    "transcode.file": transcode_file,
}
