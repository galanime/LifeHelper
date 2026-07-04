from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Awaitable, Callable

from app.config import settings

try:
    from celery import Celery
except ImportError:  # pragma: no cover
    Celery = None  # type: ignore[assignment]


TaskRunner = Callable[[], Awaitable[Any]]


@dataclass
class QueueResult:
    mode: str
    task_id: str | None = None
    result: Any | None = None


def create_celery_app(force: bool = False) -> Celery | None:
    if Celery is None:
        return None

    broker_url = settings.celery_broker_url
    if not broker_url and not force:
        return None

    return Celery(
        "lifehelper",
        broker=broker_url or "memory://",
        backend=settings.celery_result_backend or broker_url or "cache+memory://",
    )


class TaskQueue:
    def __init__(self) -> None:
        self.use_celery = settings.use_celery and bool(settings.celery_broker_url)
        self.celery_app = create_celery_app() if self.use_celery else None
        self.inline_results: dict[str, Any] = {}
        self.inline_status: dict[str, str] = {}

    async def run_or_enqueue(
        self,
        runner: TaskRunner,
        task_name: str,
        payload: dict[str, Any] | None = None,
    ) -> QueueResult:
        if self.celery_app is None:
            return await self.submit_inline(runner, task_name)

        task_id = self.enqueue_task(task_name, payload)
        return QueueResult(mode="celery", task_id=task_id)

    async def submit_inline(self, runner: TaskRunner, task_name: str) -> QueueResult:
        result = await runner()
        task_id = f"inline:{task_name}:{len(self.inline_results) + 1}"
        self.inline_results[task_id] = result
        self.inline_status[task_id] = "completed"
        return QueueResult(mode="inline", task_id=task_id, result=result)

    def get_task_status(self, task_id: str) -> QueueResult:
        if task_id in self.inline_results:
            return QueueResult(mode="inline", task_id=task_id, result=self.inline_results[task_id])

        if self.celery_app is not None:
            async_result = self.celery_app.AsyncResult(task_id)
            state = async_result.state.lower()
            payload = async_result.result if async_result.successful() else None
            return QueueResult(mode="celery", task_id=task_id, result={"state": state, "payload": payload})

        return QueueResult(mode="unknown", task_id=task_id, result=None)

    def enqueue_task(self, task_name: str, payload: dict[str, Any] | None = None) -> str:
        if self.celery_app is None:
            raise RuntimeError("Celery is not configured")

        task = self.celery_app.send_task(
            settings.celery_task_queue,
            kwargs={"task_name": task_name, "payload": payload or {}},
        )
        return task.id
