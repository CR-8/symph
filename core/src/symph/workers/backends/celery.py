from __future__ import annotations

import logging
from typing import Any

from symph.workers import Task, TaskHandler

_logger = logging.getLogger(__name__)


class CeleryBackend:
    def __init__(self, broker_url: str, result_backend: str) -> None:
        self._broker_url = broker_url
        self._result_backend = result_backend
        self._app: Any = None
        self._handlers: dict[str, TaskHandler] = {}

    async def start(self, concurrency: int = 4) -> None:
        try:
            from celery import Celery  # type: ignore[import-not-found]
        except ImportError:
            msg = "celery is not installed. Install with: pip install symph[celery]"
            raise ImportError(msg) from None

        self._app = Celery("symph", broker=self._broker_url, backend=self._result_backend)
        self._app.conf.worker_concurrency = concurrency
        _logger.info("CeleryBackend started (broker=%s)", self._broker_url)

    async def stop(self, graceful: bool = True) -> None:
        if self._app is not None:
            self._app.close()
        _logger.info("CeleryBackend stopped")

    def register_handler(self, task_type: str, handler: TaskHandler) -> None:
        if self._app is None:
            msg = "CeleryBackend not started"
            raise RuntimeError(msg)

        @self._app.task(name=task_type, bind=True, max_retries=3)  # type: ignore
        def celery_task(self_celery: Any, payload: dict[str, Any]) -> Any:
            from collections.abc import Awaitable as _Awaitable
            task = Task(type=task_type, payload=payload)
            rv = handler(task)
            import asyncio
            if isinstance(rv, _Awaitable):
                return asyncio.run(rv)  # type: ignore[arg-type]
            return rv

        self._handlers[task_type] = celery_task
