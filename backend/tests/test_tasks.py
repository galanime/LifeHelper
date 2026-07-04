from app.tasks import run_task


def test_run_task_returns_completed_payload_for_generic_task() -> None:
    result = run_task("demo-task")

    assert result["task_name"] == "demo-task"
    assert result["status"] == "completed"


def test_run_task_executes_chat_payload() -> None:
    result = run_task(
        "chat",
        {"session_id": "worker-session", "message": "Please plan a Shanghai day trip"},
    )

    assert result["session_id"] == "worker-session"
    assert result["intent"] == "planning"
    assert isinstance(result["tasks"], list)
