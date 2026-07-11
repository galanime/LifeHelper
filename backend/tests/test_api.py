from fastapi.testclient import TestClient

from app.main import app
from app.queue import QueueResult
from app.schemas import ProgressSnapshotResponse
from app import service as service_module


client = TestClient(app)


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_runtime_status_reports_current_configuration() -> None:
    response = client.get("/api/runtime")

    assert response.status_code == 200
    payload = response.json()
    assert payload["llm_provider"] in {"mock", "openai-compatible"}
    assert isinstance(payload["llm_message"], str)
    assert payload["search_provider"]
    assert isinstance(payload["search_message"], str)
    assert payload["weather_provider"]
    assert isinstance(payload["weather_ready"], bool)
    assert isinstance(payload["weather_message"], str)
    assert payload["map_provider"]
    assert isinstance(payload["map_ready"], bool)
    assert isinstance(payload["map_message"], str)
    assert payload["session_backend"] in {"memory", "redis", "postgres"}
    assert isinstance(payload["session_message"], str)
    assert payload["queue_mode"] in {"inline", "celery"}
    assert isinstance(payload["queue_message"], str)
    assert isinstance(payload["auth_enabled"], bool)
    assert isinstance(payload["auth_message"], str)


def test_ready_status_reports_default_stack_ready() -> None:
    response = client.get("/api/ready")

    assert response.status_code == 200
    payload = response.json()
    assert payload["ready"] is True
    assert payload["checks"]["service"] is True
    assert payload["checks"]["search"] is True
    assert payload["checks"]["weather"] is True
    assert payload["checks"]["map"] is True
    assert payload["checks"]["session"] is True
    assert payload["checks"]["queue"] is True
    assert payload["checks"]["auth"] is True
    assert isinstance(payload["messages"], list)


def test_demo_readiness_reports_project_completion_areas() -> None:
    response = client.get("/api/demo-readiness")

    assert response.status_code == 200
    payload = response.json()
    assert 0 < payload["overall_completion"] <= 1
    assert len(payload["items"]) == 5
    areas = {item["area"] for item in payload["items"]}
    assert {
        "Agent workflow",
        "Tool coverage",
        "Observability",
        "Frontend demo",
        "Infrastructure",
    } == areas
    assert all(item["status"] in {"ready", "partial", "missing"} for item in payload["items"])
    assert all(item["summary"] for item in payload["items"])


def test_evaluation_dashboard_reports_empty_state(tmp_path) -> None:
    previous_store = service_module.agent_service.evaluation_store
    service_module.agent_service.evaluation_store = service_module.agent_service.evaluation_store.__class__(
        path=str(tmp_path / "evaluations-empty.jsonl")
    )

    try:
        response = client.get("/api/evaluations")

        assert response.status_code == 200
        assert response.json() == {
            "runs": 0,
            "average_task_completion_rate": 0.0,
            "average_response_time_ms": 0.0,
            "average_tool_selection_accuracy": 0.0,
            "completed_tasks": 0,
            "total_tasks": 0,
            "tool_successes": 0,
            "tool_failures": 0,
            "trace_steps": 0,
            "retry_count": 0,
            "retry_rate": 0.0,
            "human_ratings": 0,
            "average_human_score": None,
            "recent": [],
        }
    finally:
        service_module.agent_service.evaluation_store = previous_store


def test_debug_report_reports_empty_session_state() -> None:
    previous_responses = service_module.agent_service.latest_responses
    service_module.agent_service.latest_responses = {}

    try:
        response = client.get("/api/sessions/no-run-session/debug-report")

        assert response.status_code == 200
        payload = response.json()
        assert payload["session_id"] == "no-run-session"
        assert "No completed agent run is available" in payload["markdown"]
    finally:
        service_module.agent_service.latest_responses = previous_responses


def test_session_replay_reports_empty_session_state() -> None:
    previous_responses = service_module.agent_service.latest_responses
    service_module.agent_service.latest_responses = {}

    try:
        response = client.get("/api/sessions/no-run-session/replay")

        assert response.status_code == 200
        payload = response.json()
        assert payload["session_id"] == "no-run-session"
        assert payload["available"] is False
        assert payload["events"] == []
        assert payload["tasks"] == []
        assert "No completed agent run is available" in payload["markdown"]
    finally:
        service_module.agent_service.latest_responses = previous_responses


def test_progress_reports_idle_session_state() -> None:
    response = client.get("/api/sessions/no-progress-session/progress")

    assert response.status_code == 200
    assert response.json() == {
        "session_id": "no-progress-session",
        "status": "idle",
        "current_step": "waiting",
        "current_tool": None,
        "completed_steps": [],
        "pending_steps": [],
        "errors": [],
        "tasks": [],
        "trace_tail": [],
    }


def test_progress_stream_emits_snapshot_and_done_event() -> None:
    previous_snapshots = service_module.agent_service.progress_snapshots
    service_module.agent_service.progress_snapshots = {
        "stream-session": ProgressSnapshotResponse(
            session_id="stream-session",
            status="completed",
            current_step="final",
            completed_steps=["intent", "final"],
        )
    }

    try:
        with client.stream("GET", "/api/sessions/stream-session/progress/stream") as response:
            body = response.read().decode()

        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        assert "event: progress" in body
        assert '"session_id":"stream-session"' in body
        assert "event: done" in body
    finally:
        service_module.agent_service.progress_snapshots = previous_snapshots


def test_run_calendar_tool_adds_and_checks_conflicts() -> None:
    previous_events = service_module.agent_service.calendar_tool.events
    service_module.agent_service.calendar_tool.events = []

    try:
        added = client.post(
            "/api/tools/run",
            json={
                "tool_name": "calendar_manager",
                "action": "add_event",
                "params": {
                    "title": "Portfolio review",
                    "start": "2026-06-18T09:00:00",
                    "end": "2026-06-18T10:00:00",
                    "reminder_minutes": 20,
                },
            },
        )
        conflict = client.post(
            "/api/tools/run",
            json={
                "tool_name": "calendar_manager",
                "action": "check_conflict",
                "params": {
                    "title": "Mock interview",
                    "start": "2026-06-18T09:30:00",
                    "end": "2026-06-18T10:30:00",
                },
            },
        )

        assert added.status_code == 200
        assert added.json()["status"] == "done"
        assert "Calendar event added:" in added.json()["output"]
        assert conflict.status_code == 200
        assert conflict.json()["status"] == "done"
        assert "- Result: overlaps found" in conflict.json()["output"]
        assert "Portfolio review" in conflict.json()["output"]
    finally:
        service_module.agent_service.calendar_tool.events = previous_events


def test_run_tool_reports_unknown_tool() -> None:
    response = client.post(
        "/api/tools/run",
        json={"tool_name": "missing_tool", "action": "run", "params": {}},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "error"
    assert payload["error"] == "Unknown tool: missing_tool"


def test_run_note_tool_returns_manual_output() -> None:
    response = client.post(
        "/api/tools/run",
        json={
            "tool_name": "note_generator",
            "action": "run",
            "params": {"content": "Summarize this manual tool run."},
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "done"
    assert payload["tool_name"] == "note_generator"
    assert "Structured notes:" in payload["output"]


def test_chat_pipeline(tmp_path) -> None:
    previous_store = service_module.agent_service.evaluation_store
    previous_responses = service_module.agent_service.latest_responses
    service_module.agent_service.evaluation_store = service_module.agent_service.evaluation_store.__class__(
        path=str(tmp_path / "evaluations-chat.jsonl")
    )
    service_module.agent_service.latest_responses = {}

    response = client.post(
        "/api/chat",
        json={"session_id": "test-session", "message": "Please plan a Shanghai day trip"},
    )

    try:
        assert response.status_code == 200
        payload = response.json()
        assert payload["intent"] == "planning"
        assert len(payload["tasks"]) == 6
        assert "calendar_manager" in payload["tools_used"]
        assert payload["answer"] if "answer" in payload else True
        assert payload["evaluation"]["task_completion_rate"] == 1.0
        assert payload["evaluation"]["completed_tasks"] == 6
        assert payload["evaluation"]["total_tasks"] == 6
        assert payload["evaluation"]["tool_successes"] == 6
        assert payload["evaluation"]["tool_failures"] == 0
        assert payload["evaluation"]["tool_selection_accuracy"] == 1.0
        assert payload["evaluation"]["trace_steps"] == len(payload["trace"])
        assert payload["evaluation"]["retry_count"] == 0
        assert payload["evaluation"]["response_time_ms"] >= 0
        assert all(entry["started_at"] for entry in payload["trace"])
        assert all(entry["duration_ms"] >= 0 for entry in payload["trace"])
        assert {entry["task_id"] for entry in payload["trace"] if entry["step"] == "tool"} == {
            task["id"] for task in payload["tasks"]
        }
        assert any("Suggested schedule:" in entry["detail"] for entry in payload["trace"] if entry["step"] == "tool")

        dashboard_response = client.get("/api/evaluations")
        dashboard = dashboard_response.json()
        assert dashboard_response.status_code == 200
        assert dashboard["runs"] == 1
        assert dashboard["average_task_completion_rate"] == 1.0
        assert dashboard["average_response_time_ms"] == payload["evaluation"]["response_time_ms"]
        assert dashboard["completed_tasks"] == 6
        assert dashboard["total_tasks"] == 6
        assert dashboard["tool_successes"] == 6
        assert dashboard["tool_failures"] == 0
        assert dashboard["average_tool_selection_accuracy"] == 1.0
        assert dashboard["trace_steps"] == payload["evaluation"]["trace_steps"]
        assert dashboard["retry_count"] == 0
        assert dashboard["retry_rate"] == 0.0
        assert dashboard["recent"][0]["session_id"] == "test-session"
        assert dashboard["recent"][0]["summary"] == payload["evaluation"]

        score_response = client.post(
            "/api/evaluations/human-score",
            json={"session_id": "test-session", "score": 5, "note": "clear result"},
        )
        assert score_response.status_code == 200
        assert score_response.json() == {
            "session_id": "test-session",
            "score": 5,
            "note": "clear result",
        }
        scored_dashboard = client.get("/api/evaluations").json()
        assert scored_dashboard["human_ratings"] == 1
        assert scored_dashboard["average_human_score"] == 5.0
        assert scored_dashboard["recent"][0]["human_score"] == 5
        assert scored_dashboard["recent"][0]["human_note"] == "clear result"

        progress_response = client.get("/api/sessions/test-session/progress")
        progress = progress_response.json()
        assert progress_response.status_code == 200
        assert progress["status"] == "completed"
        assert progress["current_step"] == "final"
        assert progress["pending_steps"] == []
        assert "final" in progress["completed_steps"]
        assert [task["id"] for task in progress["tasks"]] == [task["id"] for task in payload["tasks"]]
        assert all(task["status"] == "done" for task in progress["tasks"])
        assert progress["trace_tail"]

        report_response = client.get("/api/sessions/test-session/debug-report")
        report = report_response.json()
        assert report_response.status_code == 200
        assert report["session_id"] == "test-session"
        assert "# LifeHelper Debug Report: test-session" in report["markdown"]
        assert "## Task Graph" in report["markdown"]
        assert "## Trace Replay" in report["markdown"]
        assert "`calendar_manager`" in report["markdown"]
        assert " ms):" in report["markdown"]
        assert report["replay_events"]
        assert report["replay_tasks"]
        assert report["final_answer"] == payload["answer"]
        assert report["evaluation"] == payload["evaluation"]

        replay_response = client.get("/api/sessions/test-session/replay")
        replay = replay_response.json()
        assert replay_response.status_code == 200
        assert replay["session_id"] == "test-session"
        assert replay["available"] is True
        assert replay["events"][0]["stage"] == "intent"
        assert any(event["stage"] == "tool" for event in replay["events"])
        assert replay["events"][-1]["stage"] == "answer"
        assert replay["tasks"] == payload["tasks"]
        assert replay["final_answer"] == payload["answer"]
        assert replay["evaluation"] == payload["evaluation"]
    finally:
        service_module.agent_service.evaluation_store = previous_store
        service_module.agent_service.latest_responses = previous_responses


def test_chat_rejects_blank_message() -> None:
    response = client.post(
        "/api/chat",
        json={"session_id": "blank-session", "message": "   "},
    )

    assert response.status_code == 422


def test_async_chat_rejects_blank_message() -> None:
    response = client.post(
        "/api/chat/async",
        json={"session_id": "blank-async-session", "message": "\n\t"},
    )

    assert response.status_code == 422


def test_weather_chat_pipeline() -> None:
    response = client.post(
        "/api/chat",
        json={"session_id": "weather-session", "message": "What is the weather forecast for Shanghai?"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["intent"] == "weather"
    assert payload["tools_used"] == ["weather_lookup", "note_generator"]
    assert [task["id"] for task in payload["tasks"]] == ["task-weather", "task-summary"]
    assert any("Weather guidance:" in entry["detail"] for entry in payload["trace"] if entry["step"] == "tool")


def test_route_chat_pipeline() -> None:
    response = client.post(
        "/api/chat",
        json={"session_id": "route-session", "message": "Give me transit directions from the Bund to Xintiandi"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["intent"] == "route"
    assert payload["tools_used"] == ["route_planner", "note_generator"]
    assert [task["id"] for task in payload["tasks"]] == ["task-route", "task-summary"]
    assert any("Route guidance:" in entry["detail"] for entry in payload["trace"] if entry["step"] == "tool")


def test_food_chat_pipeline() -> None:
    response = client.post(
        "/api/chat",
        json={"session_id": "food-session", "message": "Recommend a restaurant and coffee stop near the Bund"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["intent"] == "food"
    assert payload["tools_used"] == ["food_recommender", "note_generator"]
    assert [task["id"] for task in payload["tasks"]] == ["task-food", "task-summary"]
    assert any("Food recommendations:" in entry["detail"] for entry in payload["trace"] if entry["step"] == "tool")


def test_deal_chat_pipeline() -> None:
    response = client.post(
        "/api/chat",
        json={"session_id": "deal-session", "message": "Find a coupon and compare the price for brunch"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["intent"] == "deal"
    assert payload["tools_used"] == ["deal_finder", "note_generator"]
    assert [task["id"] for task in payload["tasks"]] == ["task-deal", "task-summary"]
    assert any("Deal guidance:" in entry["detail"] for entry in payload["trace"] if entry["step"] == "tool")


def test_image_chat_pipeline() -> None:
    response = client.post(
        "/api/chat",
        json={"session_id": "image-session", "message": "Inspect this screenshot and summarize the visible layout"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["intent"] == "image"
    assert payload["tools_used"] == ["image_inspector", "note_generator"]
    assert [task["id"] for task in payload["tasks"]] == ["task-image", "task-summary"]
    assert any(
        "Visual inspection guidance:" in entry["detail"]
        for entry in payload["trace"]
        if entry["step"] == "tool"
    )


def test_async_chat_pipeline() -> None:
    submit_response = client.post(
        "/api/chat/async",
        json={"session_id": "async-session", "message": "Please summarize this request"},
    )
    assert submit_response.status_code == 200

    submit_payload = submit_response.json()
    assert "task_id" in submit_payload
    assert submit_payload["status"] == "completed"

    status_response = client.get(f"/api/tasks/{submit_payload['task_id']}")
    assert status_response.status_code == 200
    status_payload = status_response.json()
    assert status_payload["status"] == "completed"
    assert isinstance(status_payload["result"], dict)


def test_async_chat_primes_progress_snapshot() -> None:
    previous_queue = service_module.agent_service.task_queue
    previous_snapshots = service_module.agent_service.progress_snapshots

    class FakeQueue:
        async def run_or_enqueue(self, runner, task_name: str, payload: dict | None = None):
            return QueueResult(mode="celery", task_id="queued-task")

    service_module.agent_service.task_queue = FakeQueue()
    service_module.agent_service.progress_snapshots = {
        "queued-session": ProgressSnapshotResponse(
            session_id="queued-session",
            status="completed",
            current_step="final",
        )
    }

    try:
        response = client.post(
            "/api/chat/async",
            json={"session_id": "queued-session", "message": "Please summarize this request"},
        )

        assert response.status_code == 200
        assert response.json() == {"task_id": "queued-task", "status": "queued", "mode": "celery"}
        progress = client.get("/api/sessions/queued-session/progress").json()
        assert progress["status"] == "running"
        assert progress["current_step"] == "queued"
    finally:
        service_module.agent_service.task_queue = previous_queue
        service_module.agent_service.progress_snapshots = previous_snapshots


def test_async_task_status_maps_celery_success_payload() -> None:
    previous_queue = service_module.agent_service.task_queue

    class FakeQueue:
        def get_task_status(self, task_id: str):
            return QueueResult(
                mode="celery",
                task_id=task_id,
                result={"state": "success", "payload": {"answer": "done"}},
            )

    service_module.agent_service.task_queue = FakeQueue()

    try:
        response = client.get("/api/tasks/celery-task-1")
        assert response.status_code == 200
        assert response.json() == {
            "task_id": "celery-task-1",
            "status": "completed",
            "result": {"answer": "done"},
        }
    finally:
        service_module.agent_service.task_queue = previous_queue


def test_async_task_status_maps_celery_running_payload() -> None:
    previous_queue = service_module.agent_service.task_queue

    class FakeQueue:
        def get_task_status(self, task_id: str):
            return QueueResult(
                mode="celery",
                task_id=task_id,
                result={"state": "started", "payload": None},
            )

    service_module.agent_service.task_queue = FakeQueue()

    try:
        response = client.get("/api/tasks/celery-task-1")
        assert response.status_code == 200
        assert response.json() == {
            "task_id": "celery-task-1",
            "status": "running",
            "result": {"state": "started"},
        }
    finally:
        service_module.agent_service.task_queue = previous_queue


def test_async_task_status_reports_missing_task() -> None:
    response = client.get("/api/tasks/missing-task-id")

    assert response.status_code == 200
    assert response.json() == {
        "task_id": "missing-task-id",
        "status": "missing",
        "result": {"message": "Task id was not found in the active queue backend."},
    }
