from __future__ import annotations

import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from symph.workers import Task, TaskHandler, TaskStatus

_logger = logging.getLogger(__name__)


class ThreadPoolBackend:
    def __init__(self, max_workers: int = 4) -> None:
        self._pool = ThreadPoolExecutor(max_workers=max_workers)
        self._handlers: dict[str, TaskHandler] = {}
        self._results: dict[str, Any] = {}
        self._loop: asyncio.AbstractEventLoop | None = None

    async def start(self, concurrency: int = 4) -> None:
        self._pool = ThreadPoolExecutor(max_workers=concurrency)
        self._loop = asyncio.get_running_loop()
        _logger.info("ThreadPoolBackend started (workers=%d)", concurrency)

    async def stop(self, graceful: bool = True) -> None:
        self._pool.shutdown(wait=graceful)
        _logger.info("ThreadPoolBackend stopped")

    def register_handler(self, task_type: str, handler: TaskHandler) -> None:
        self._handlers[task_type] = handler

    async def execute(self, task: Task) -> Any:
        handler = self._handlers.get(task.type)
        if handler is None:
            msg = f"No handler registered for task type: {task.type}"
            raise ValueError(msg)

        loop = self._loop or asyncio.get_running_loop()

        def _run_sync() -> Any:
            try:
                return asyncio.run(handler(task))  # type: ignore[arg-type]
            except Exception as exc:
                task.status = TaskStatus.FAILED
                task.error = str(exc)
                raise

        result: Any = await loop.run_in_executor(self._pool, _run_sync)
        return result
