from __future__ import annotations

from symph.workers import Task, TASK_TYPES


class TaskRouter:
    QUEUE_BY_PRIORITY: dict[int, str] = {
        0: "high", 1: "high", 2: "high", 3: "high", 4: "high",
        5: "default", 6: "default", 7: "default",
        8: "low", 9: "low", 10: "low",
    }

    def get_queue(self, task: Task) -> str:
        type_queue = TASK_TYPES.get(task.type)
        if type_queue:
            return type_queue
        return self.QUEUE_BY_PRIORITY.get(task.priority, "default")


router = TaskRouter()
