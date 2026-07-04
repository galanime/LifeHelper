import pytest

from app.queue import TaskQueue


class FakeAsyncResult:
    def __init__(self, state: str, result=None, success: bool = False) -> None:
        self.state = state
        self.result = result
        self._success = success

    def successful(self) -> bool:
        return self._success


class FakeCeleryApp:
    def __init__(self, async_result: FakeAsyncResult | None = None) -> None:
        self.async_result = async_result or FakeAsyncResult("PENDING")
        self.sent_tasks: list[tuple[str, dict[str, object]]] = []

    def send_task(self, task_name: str, kwargs: dict[str, object]):
        self.sent_tasks.append((task_name, kwargs))

        class Result:
            id = "celery-task-1"

        return Result()

    def AsyncResult(self, task_id: str) -> FakeAsyncResult:
        return self.async_result


@pytest.mark.anyio
async def test_task_queue_runs_inline_when_celery_disabled() -> None:
    queue = TaskQueue()
    queue.use_celery = False
    queue.celery_app = None

    async def runner() -> str:
        return "done"

    result = await queue.run_or_enqueue(runner, "demo-task")

    assert result.mode == "inline"
    assert result.result == "done"
    assert result.task_id is not None
    assert queue.get_task_status(result.task_id).result == "done"


def test_task_queue_enqueues_configured_worker_task() -> None:
    queue = TaskQueue()
    queue.celery_app = FakeCeleryApp()

    task_id = queue.enqueue_task("chat", {"message": "hello"})

    assert task_id == "celery-task-1"
    assert queue.celery_app.sent_tasks == [
        (
            "app.tasks.run_task",
            {"task_name": "chat", "payload": {"message": "hello"}},
        )
    ]


def test_get_task_status_returns_celery_payload_when_available() -> None:
    queue = TaskQueue()
    queue.celery_app = FakeCeleryApp(
        async_result=FakeAsyncResult(
            "SUCCESS",
            result={"answer": "done"},
            success=True,
        )
    )

    result = queue.get_task_status("celery-task-1")

    assert result.mode == "celery"
    assert result.result == {"state": "success", "payload": {"answer": "done"}}


def test_get_task_status_reports_unknown_for_missing_task() -> None:
    queue = TaskQueue()
    queue.use_celery = False
    queue.celery_app = None

    result = queue.get_task_status("missing")

    assert result.mode == "unknown"
