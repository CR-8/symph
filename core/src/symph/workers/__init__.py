from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class TaskStatus(str):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


TaskHandler = Callable[["Task"], Awaitable[Any]]


class Task(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    type: str
    payload: dict[str, Any] = Field(default_factory=dict)
    priority: int = 5
    queue: str = "default"
    max_retries: int = 3
    retry_delay: int = 60
    timeout: int = 300
    scheduled_at: datetime | None = None
    feature_flag: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: str = TaskStatus.PENDING
    error: str | None = None


TASK_TYPES: dict[str, str] = {
    "scan.library": "high",
    "scan.file": "high",
    "import.file": "high",
    "transcode.file": "default",
    "metadata.enrich": "default",
    "cache.cleanup": "low",
    "ai.embed": "low",
    "storage.migrate": "low",
}

TASK_TYPE_DESCRIPTIONS: dict[str, str] = {
    "scan.library": "Full library scan",
    "scan.file": "Single file scan",
    "import.file": "File import",
    "transcode.file": "Audio transcoding",
    "metadata.enrich": "External metadata lookup",
    "cache.cleanup": "Cache eviction",
    "ai.embed": "AI embedding generation",
    "storage.migrate": "Tier migration",
}
