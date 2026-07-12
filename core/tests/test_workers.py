from __future__ import annotations

import pytest

from symph.workers import Task, TASK_TYPES, TASK_TYPE_DESCRIPTIONS, TaskStatus
from symph.workers.router import TaskRouter
from symph.workers.backends.threadpool import ThreadPoolBackend
from symph.workers.tasks import BUILTIN_TASK_HANDLERS, scan_library


class TestTaskModel:
    def test_default_values(self) -> None:
        t = Task(type="test.task", payload={"key": "val"})
        assert t.type == "test.task"
        assert t.payload == {"key": "val"}
        assert t.priority == 5
        assert t.queue == "default"
        assert t.max_retries == 3
        assert t.timeout == 300
        assert t.status == TaskStatus.PENDING
        assert t.error is None
        assert t.id is not None
        assert t.created_at is not None

    def test_task_types(self) -> None:
        assert TASK_TYPES["scan.library"] == "high"
        assert TASK_TYPES["transcode.file"] == "default"
        assert TASK_TYPES["cache.cleanup"] == "low"

    def test_task_type_descriptions(self) -> None:
        assert "scan.library" in TASK_TYPE_DESCRIPTIONS
        assert "transcode.file" in TASK_TYPE_DESCRIPTIONS


class TestTaskRouter:
    def test_queue_by_type(self) -> None:
        r = TaskRouter()
        t = Task(type="scan.library")
        assert r.get_queue(t) == "high"

    def test_queue_by_priority(self) -> None:
        r = TaskRouter()
        t = Task(type="unknown", priority=9)
        assert r.get_queue(t) == "low"

    def test_default_queue_for_unknown(self) -> None:
        r = TaskRouter()
        t = Task(type="unknown.unknown")
        assert r.get_queue(t) == "default"

    def test_priority_mapping(self) -> None:
        r = TaskRouter()
        assert r.QUEUE_BY_PRIORITY[0] == "high"
        assert r.QUEUE_BY_PRIORITY[5] == "default"
        assert r.QUEUE_BY_PRIORITY[10] == "low"


class TestThreadPoolBackend:
    @pytest.fixture
    async def backend(self) -> ThreadPoolBackend:
        b = ThreadPoolBackend(max_workers=2)
        await b.start(concurrency=2)
        yield b
        await b.stop()

    async def test_register_and_execute(self, backend: ThreadPoolBackend) -> None:
        results: list[str] = []

        async def handler(task: Task) -> str:
            results.append(task.payload["msg"])
            return "done"

        backend.register_handler("test.echo", handler)
        task = Task(type="test.echo", payload={"msg": "hello"})
        result = await backend.execute(task)
        assert result == "done"
        assert results == ["hello"]

    async def test_no_handler(self, backend: ThreadPoolBackend) -> None:
        task = Task(type="no.handler", payload={})
        with pytest.raises(ValueError, match="No handler registered"):
            await backend.execute(task)

    async def test_handler_exception(self, backend: ThreadPoolBackend) -> None:
        async def failing_handler(task: Task) -> None:
            raise RuntimeError("task failed")

        backend.register_handler("test.fail", failing_handler)
        task = Task(type="test.fail", payload={})
        with pytest.raises(RuntimeError, match="task failed"):
            await backend.execute(task)

    async def test_multiple_handlers(self, backend: ThreadPoolBackend) -> None:
        results: dict[str, int] = {"a": 0, "b": 0}

        async def handler_a(task: Task) -> None:
            results["a"] += 1

        async def handler_b(task: Task) -> None:
            results["b"] += 1

        backend.register_handler("type.a", handler_a)
        backend.register_handler("type.b", handler_b)
        await backend.execute(Task(type="type.a", payload={}))
        await backend.execute(Task(type="type.a", payload={}))
        await backend.execute(Task(type="type.b", payload={}))
        assert results == {"a": 2, "b": 1}

    async def test_concurrent_execution(self, backend: ThreadPoolBackend) -> None:
        import asyncio

        results: list[int] = []

        async def slow_handler(task: Task) -> None:
            await asyncio.sleep(0.05)
            results.append(task.payload["n"])

        backend.register_handler("test.slow", slow_handler)
        t1 = Task(type="test.slow", payload={"n": 1})
        t2 = Task(type="test.slow", payload={"n": 2})
        await asyncio.gather(backend.execute(t1), backend.execute(t2))
        assert len(results) == 2
        assert 1 in results
        assert 2 in results

    async def test_builtin_scan_library(self, backend: ThreadPoolBackend) -> None:
        backend.register_handler("scan.library", scan_library)
        task = Task(type="scan.library", payload={"library_id": "abc"})
        result = await backend.execute(task)
        assert result["status"] == "completed"
        assert result["library_id"] == "abc"


class TestBuiltinTasks:
    def test_BUILTIN_TASK_HANDLERS(self) -> None:
        assert "scan.library" in BUILTIN_TASK_HANDLERS
        assert "scan.file" in BUILTIN_TASK_HANDLERS
        assert "transcode.file" in BUILTIN_TASK_HANDLERS
