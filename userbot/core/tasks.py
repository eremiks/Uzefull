from __future__ import annotations

import asyncio
import time
import uuid
from typing import Any, Callable, Coroutine

from userbot.core.logger import logger


class ManagedTask:
    def __init__(self, task_id: str, name: str, task: asyncio.Task[Any]) -> None:
        self.id = task_id
        self.name = name
        self.task = task
        self.start_time = time.time()


class TaskManager:
    def __init__(self) -> None:
        self._tasks: dict[str, ManagedTask] = {}

    def create_task(
        self,
        coro: Coroutine[Any, Any, Any],
        name: str = "unnamed_task",
        on_error: Callable[[Exception], None] | None = None,
    ) -> str:
        task_id = str(uuid.uuid4())[:8]

        async def _runner() -> None:
            try:
                await coro
            except asyncio.CancelledError:
                logger.debug("Managed task %s (%s) cancelled", name, task_id)
            except Exception as exc:
                logger.exception("Managed task %s (%s) failed: %s", name, task_id, exc)
                if on_error:
                    try:
                        on_error(exc)
                    except Exception:
                        pass
            finally:
                self._tasks.pop(task_id, None)

        async_task = asyncio.create_task(_runner())
        managed = ManagedTask(task_id, name, async_task)
        self._tasks[task_id] = managed
        logger.debug("Created managed task %s (%s)", name, task_id)
        return task_id

    def cancel_task(self, task_id: str) -> bool:
        managed = self._tasks.get(task_id)
        if not managed:
            return False
        managed.task.cancel()
        self._tasks.pop(task_id, None)
        logger.info("Cancelled managed task %s (%s)", managed.name, task_id)
        return True

    def list_tasks(self) -> list[dict[str, Any]]:
        now = time.time()
        return [
            {
                "id": t.id,
                "name": t.name,
                "running_for": round(now - t.start_time, 2),
                "done": t.task.done(),
            }
            for t in self._tasks.values()
        ]

    def cancel_all(self) -> int:
        count = 0
        for task_id in list(self._tasks.keys()):
            if self.cancel_task(task_id):
                count += 1
        return count


task_manager = TaskManager()
