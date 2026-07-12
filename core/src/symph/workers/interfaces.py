from __future__ import annotations

from datetime import timedelta
from typing import Any, Protocol

from symph.workers import Task, TaskHandler


class ITaskQueue(Protocol):
    async def enqueue(
        self,
        task: Task,
        queue: str = "default",
        delay: timedelta | None = None,
    ) -> str: ...

    async def enqueue_batch(
        self,
        tasks: list[Task],
        queue: str = "default",
    ) -> list[str]: ...

    async def cancel(self, task_id: str) -> bool: ...

    async def get_status(self, task_id: str) -> str: ...

    async def get_result(self, task_id: str, timeout: int = 30) -> Any: ...


class IWorkerBackend(Protocol):
    async def start(self, concurrency: int = 4) -> None: ...

    async def stop(self, graceful: bool = True) -> None: ...

    def register_handler(self, task_type: str, handler: TaskHandler) -> None: ...
