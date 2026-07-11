import tempfile
from pathlib import Path

import pytest

from app.agent.evaluation_store import EvaluationStore
from app.agent.session import MemorySessionStore, SessionManager
from app.schemas import ChatRequest, HumanScoreRequest
from app.service import AgentService
from app.tools import ToolResult


class FakeSearchTool:
    name = "web_search"
    description = "fake search"
    category = "research"

    def __init__(self) -> None:
        self.calls: list[str] = []

    async def run(self, query: str) -> ToolResult:
        self.calls.append(query)
        return ToolResult(name=self.name, output=f"search context for {query}")


class FakeCalendarTool:
    name = "calendar_manager"
    description = "fake calendar"
    category = "planning"

    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    async def run(self, action: str, context: str = "") -> ToolResult:
        self.calls.append((action, context))
        return ToolResult(name=self.name, output=f"plan from {context}")


class FakeNoteTool:
    name = "note_generator"
    description = "fake notes"
    category = "writing"

    def __init__(self) -> None:
        self.calls: list[str] = []

    async def run(self, content: str) -> ToolResult:
        self.calls.append(content)
        return ToolResult(name=self.name, output=f"notes from {content}")


class FakeWeatherTool:
    name = "weather_lookup"
    description = "fake weather"
    category = "utility"

    def __init__(self) -> None:
        self.calls: list[str] = []

    async def run(self, location: str) -> ToolResult:
        self.calls.append(location)
        return ToolResult(name=self.name, output=f"weather context for {location}")


class FakeRouteTool:
    name = "route_planner"
    description = "fake route"
    category = "utility"

    def __init__(self) -> None:
        self.calls: list[str] = []

    async def run(self, request: str) -> ToolResult:
        self.calls.append(request)
        return ToolResult(name=self.name, output=f"route context for {request}")


class FakeFoodTool:
    name = "food_recommender"
    description = "fake food"
    category = "lifestyle"

    def __init__(self) -> None:
        self.calls: list[str] = []

    async def run(self, request: str) -> ToolResult:
        self.calls.append(request)
        return ToolResult(name=self.name, output=f"food context for {request}")


class FakeDealTool:
    name = "deal_finder"
    description = "fake deal"
    category = "shopping"

    def __init__(self) -> None:
        self.calls: list[str] = []

    async def run(self, request: str) -> ToolResult:
        self.calls.append(request)
        return ToolResult(name=self.name, output=f"deal context for {request}")


class FakeImageTool:
    name = "image_inspector"
    description = "fake image"
    category = "multimodal"

    def __init__(self) -> None:
        self.calls: list[str] = []

    async def run(self, request: str) -> ToolResult:
        self.calls.append(request)
        return ToolResult(name=self.name, output=f"image context for {request}")


class FakeLLMProvider:
    async def compose_final_answer(self, intent: str, original_message: str, context: str) -> str:
        return f"final:{intent}:{original_message}:{context}"


class FailingSearchTool(FakeSearchTool):
    async def run(self, query: str) -> ToolResult:
        raise RuntimeError("search unavailable")


def build_test_service(
    search_tool: FakeSearchTool | None = None,
    calendar_tool: FakeCalendarTool | None = None,
    note_tool: FakeNoteTool | None = None,
    weather_tool: FakeWeatherTool | None = None,
    route_tool: FakeRouteTool | None = None,
    food_tool: FakeFoodTool | None = None,
    deal_tool: FakeDealTool | None = None,
    image_tool: FakeImageTool | None = None,
    evaluation_path: str | None = None,
) -> AgentService:
    service = AgentService()
    service.sessions = SessionManager(store=MemorySessionStore())
    service.search_tool = search_tool or FakeSearchTool()
    service.calendar_tool = calendar_tool or FakeCalendarTool()
    service.weather_tool = weather_tool or FakeWeatherTool()
    service.route_tool = route_tool or FakeRouteTool()
    service.food_tool = food_tool or FakeFoodTool()
    service.deal_tool = deal_tool or FakeDealTool()
    service.image_tool = image_tool or FakeImageTool()
    service.note_tool = note_tool or FakeNoteTool()
    service.llm_provider = FakeLLMProvider()
    if evaluation_path is None:
        evaluation_path = str(Path(tempfile.mkdtemp()) / "evaluations.jsonl")
    service.evaluation_store = EvaluationStore(evaluation_path)
    service.tool_map = {
        service.search_tool.name: service.search_tool,
        service.calendar_tool.name: service.calendar_tool,
        service.weather_tool.name: service.weather_tool,
        service.route_tool.name: service.route_tool,
        service.food_tool.name: service.food_tool,
        service.deal_tool.name: service.deal_tool,
        service.image_tool.name: service.image_tool,
        service.note_tool.name: service.note_tool,
    }
    return service


@pytest.mark.anyio
async def test_agent_service_planning_orchestration_preserves_dependencies() -> None:
    search_tool = FakeSearchTool()
    calendar_tool = FakeCalendarTool()
    note_tool = FakeNoteTool()
    service = build_test_service(search_tool, calendar_tool, note_tool)

    response = await service.handle_chat(
        ChatRequest(
            session_id="service-test",
            message="Please plan a Shanghai weekend trip",
        )
    )

    assert response.intent == "planning"
    assert response.tools_used == [
        "web_search",
        "weather_lookup",
        "route_planner",
        "food_recommender",
        "calendar_manager",
        "note_generator",
    ]
    assert [task.id for task in response.tasks] == [
        "task-search",
        "task-weather",
        "task-route",
        "task-food",
        "task-plan",
        "task-summary",
    ]
    assert response.tasks[4].depends_on == ["task-search", "task-weather", "task-route", "task-food"]
    assert search_tool.calls == ["Please plan a Shanghai weekend trip"]
    assert calendar_tool.calls == [
        (
            "draft_plan",
            "task-search: search context for Please plan a Shanghai weekend trip\n"
            "task-weather: weather context for Please plan a Shanghai weekend trip\n"
            "task-route: route context for Please plan a Shanghai weekend trip\n"
            "task-food: food context for Please plan a Shanghai weekend trip",
        )
    ]
    assert note_tool.calls == [
        "plan from task-search: search context for Please plan a Shanghai weekend trip\n"
        "task-weather: weather context for Please plan a Shanghai weekend trip\n"
        "task-route: route context for Please plan a Shanghai weekend trip\n"
        "task-food: food context for Please plan a Shanghai weekend trip"
    ]
    assert "Evidence used:" in response.answer
    assert response.evaluation.task_completion_rate == 1.0
    assert response.evaluation.completed_tasks == 6
    assert response.evaluation.total_tasks == 6
    assert response.evaluation.tool_successes == 6
    assert response.evaluation.tool_failures == 0
    assert response.evaluation.tool_selection_accuracy == 1.0
    assert response.evaluation.trace_steps == len(response.trace)
    assert response.evaluation.retry_count == 0
    assert response.evaluation.response_time_ms >= 0
    assert all(step.started_at for step in response.trace)
    assert all(step.duration_ms >= 0 for step in response.trace)
    tool_trace_task_ids = {step.task_id for step in response.trace if step.step == "tool"}
    assert tool_trace_task_ids == {task.id for task in response.tasks}
    dashboard = service.evaluation_dashboard()
    assert dashboard.runs == 1
    assert dashboard.average_task_completion_rate == 1.0
    assert dashboard.average_response_time_ms == response.evaluation.response_time_ms
    assert dashboard.completed_tasks == 6
    assert dashboard.total_tasks == 6
    assert dashboard.tool_successes == 6
    assert dashboard.tool_failures == 0
    assert dashboard.average_tool_selection_accuracy == 1.0
    assert dashboard.trace_steps == len(response.trace)
    assert dashboard.retry_count == 0
    assert dashboard.retry_rate == 0.0
    assert dashboard.human_ratings == 0
    assert dashboard.average_human_score is None
    assert dashboard.recent[0].session_id == "service-test"
    assert dashboard.recent[0].summary == response.evaluation
    score_response = service.score_human_evaluation(
        HumanScoreRequest(session_id="service-test", score=4, note="solid")
    )
    assert score_response.score == 4
    scored_dashboard = service.evaluation_dashboard()
    assert scored_dashboard.human_ratings == 1
    assert scored_dashboard.average_human_score == 4.0
    assert scored_dashboard.recent[0].human_note == "solid"
    report = service.debug_report("service-test")
    assert report.session_id == "service-test"
    assert "# LifeHelper Debug Report: service-test" in report.markdown
    assert "## Trace Replay" in report.markdown
    assert "`calendar_manager`" in report.markdown
    assert " ms):" in report.markdown
    assert "Task completion: 100%" in report.markdown
    assert "Retry count: 0" in report.markdown
    progress = service.get_progress("service-test")
    assert progress.status == "completed"
    assert progress.current_step == "final"
    assert progress.pending_steps == []
    assert "final" in progress.completed_steps
    assert [task.id for task in progress.tasks] == [task.id for task in response.tasks]
    assert all(task.status == "done" for task in progress.tasks)


@pytest.mark.anyio
async def test_agent_service_appends_session_progress_across_turns() -> None:
    service = build_test_service()

    first = await service.handle_chat(
        ChatRequest(session_id="service-session", message="Summarize the first note")
    )
    second = await service.handle_chat(
        ChatRequest(session_id="service-session", message="Summarize the second note")
    )

    assert first.session.messages == ["Summarize the first note"]
    assert second.session.messages == ["Summarize the first note", "Summarize the second note"]
    assert second.session.completed_steps == ["task-summary", "task-summary"]
    assert second.session.timeline == ["intent", "task-summary", "final", "intent", "task-summary", "final"]


@pytest.mark.anyio
async def test_agent_service_weather_orchestration_uses_weather_context() -> None:
    weather_tool = FakeWeatherTool()
    note_tool = FakeNoteTool()
    service = build_test_service(weather_tool=weather_tool, note_tool=note_tool)

    response = await service.handle_chat(
        ChatRequest(session_id="weather-service", message="What is the weather forecast for Shanghai?")
    )

    assert response.intent == "weather"
    assert response.tools_used == ["weather_lookup", "note_generator"]
    assert weather_tool.calls == ["What is the weather forecast for Shanghai?"]
    assert note_tool.calls == ["weather context for What is the weather forecast for Shanghai?"]
    assert "[task-weather]\nweather context" in response.answer


@pytest.mark.anyio
async def test_agent_service_route_orchestration_uses_route_context() -> None:
    route_tool = FakeRouteTool()
    note_tool = FakeNoteTool()
    service = build_test_service(route_tool=route_tool, note_tool=note_tool)

    response = await service.handle_chat(
        ChatRequest(session_id="route-service", message="Give me transit directions from the Bund to Xintiandi")
    )

    assert response.intent == "route"
    assert response.tools_used == ["route_planner", "note_generator"]
    assert route_tool.calls == ["Give me transit directions from the Bund to Xintiandi"]
    assert note_tool.calls == ["route context for Give me transit directions from the Bund to Xintiandi"]
    assert "[task-route]\nroute context" in response.answer


@pytest.mark.anyio
async def test_agent_service_food_orchestration_uses_food_context() -> None:
    food_tool = FakeFoodTool()
    note_tool = FakeNoteTool()
    service = build_test_service(food_tool=food_tool, note_tool=note_tool)

    response = await service.handle_chat(
        ChatRequest(session_id="food-service", message="Recommend a restaurant and coffee stop near the Bund")
    )

    assert response.intent == "food"
    assert response.tools_used == ["food_recommender", "note_generator"]
    assert food_tool.calls == ["Recommend a restaurant and coffee stop near the Bund"]
    assert note_tool.calls == ["food context for Recommend a restaurant and coffee stop near the Bund"]
    assert "[task-food]\nfood context" in response.answer


@pytest.mark.anyio
async def test_agent_service_deal_orchestration_uses_deal_context() -> None:
    deal_tool = FakeDealTool()
    note_tool = FakeNoteTool()
    service = build_test_service(deal_tool=deal_tool, note_tool=note_tool)

    response = await service.handle_chat(
        ChatRequest(session_id="deal-service", message="Find a coupon and compare the price for brunch")
    )

    assert response.intent == "deal"
    assert response.tools_used == ["deal_finder", "note_generator"]
    assert deal_tool.calls == ["Find a coupon and compare the price for brunch"]
    assert note_tool.calls == ["deal context for Find a coupon and compare the price for brunch"]
    assert "[task-deal]\ndeal context" in response.answer


@pytest.mark.anyio
async def test_agent_service_image_orchestration_uses_image_context() -> None:
    image_tool = FakeImageTool()
    note_tool = FakeNoteTool()
    service = build_test_service(image_tool=image_tool, note_tool=note_tool)

    response = await service.handle_chat(
        ChatRequest(session_id="image-service", message="Inspect this screenshot and summarize the visible layout")
    )

    assert response.intent == "image"
    assert response.tools_used == ["image_inspector", "note_generator"]
    assert image_tool.calls == ["Inspect this screenshot and summarize the visible layout"]
    assert note_tool.calls == ["image context for Inspect this screenshot and summarize the visible layout"]
    assert "[task-image]\nimage context" in response.answer


@pytest.mark.anyio
async def test_agent_service_records_tool_failure_and_continues_dependent_tasks() -> None:
    service = build_test_service(search_tool=FailingSearchTool())

    response = await service.handle_chat(
        ChatRequest(session_id="failure-session", message="Please plan a Shanghai weekend trip")
    )

    assert response.errors == ["search unavailable"]
    assert response.tasks[0].status == "partial"
    assert response.tasks[1].status == "done"
    assert response.tasks[2].status == "done"
    assert response.tasks[3].status == "done"
    assert response.tasks[4].status == "done"
    assert response.tasks[5].status == "done"
    assert response.evaluation.task_completion_rate == 0.83
    assert response.evaluation.completed_tasks == 5
    assert response.evaluation.total_tasks == 6
    assert response.evaluation.tool_successes == 5
    assert response.evaluation.tool_failures == 1
    assert response.evaluation.tool_selection_accuracy == 1.0
    assert response.evaluation.trace_steps == len(response.trace)
    assert response.evaluation.retry_count == 1
    assert response.evaluation.response_time_ms >= 0
    dashboard = service.evaluation_dashboard()
    assert dashboard.runs == 1
    assert dashboard.average_task_completion_rate == 0.83
    assert dashboard.average_response_time_ms == response.evaluation.response_time_ms
    assert dashboard.completed_tasks == 5
    assert dashboard.total_tasks == 6
    assert dashboard.tool_successes == 5
    assert dashboard.tool_failures == 1
    assert dashboard.average_tool_selection_accuracy == 1.0
    assert dashboard.trace_steps == len(response.trace)
    assert dashboard.retry_count == 1
    assert dashboard.retry_rate == 0.17
    progress = service.get_progress("failure-session")
    assert progress.status == "partial"
    assert progress.current_step == "final"
    assert progress.errors == ["search unavailable"]
    assert progress.tasks[0].status == "partial"
    assert all(task.status == "done" for task in progress.tasks[1:])
    assert "Limitations:" in response.answer
    assert any(
        step.status == "error" and step.task_id == "task-search" and step.tool == "web_search"
        for step in response.trace
    )
    assert all(step.duration_ms >= 0 for step in response.trace)


@pytest.mark.anyio
async def test_agent_service_persists_debug_report(tmp_path) -> None:
    service = build_test_service()
    service.debug_report_store = service.debug_report_store.__class__(
        path=str(tmp_path / "debug-reports.jsonl")
    )

    response = await service.handle_chat(
        ChatRequest(session_id="debug-session", message="Please plan a Shanghai weekend trip")
    )
    report = service.debug_report("debug-session")

    reloaded_service = build_test_service()
    reloaded_service.debug_report_store = reloaded_service.debug_report_store.__class__(
        path=str(tmp_path / "debug-reports.jsonl")
    )

    assert response.session_id == "debug-session"
    assert report.session_id == "debug-session"
    assert "# LifeHelper Debug Report: debug-session" in report.markdown
    assert "## Task Graph" in report.markdown
    assert reloaded_service.debug_report("debug-session").markdown == report.markdown


@pytest.mark.anyio
async def test_agent_service_debug_report_falls_back_to_session_summary(tmp_path) -> None:
    service = build_test_service()
    service.debug_report_store = service.debug_report_store.__class__(
        path=str(tmp_path / "empty-debug-reports.jsonl")
    )

    report = service.debug_report("missing-debug-session")

    assert report.session_id == "missing-debug-session"
    assert "No completed agent run is available" in report.markdown


@pytest.mark.anyio
async def test_agent_service_persists_and_reloads_debug_report(tmp_path) -> None:
    service = build_test_service()
    service.debug_report_store = service.debug_report_store.__class__(
        path=str(tmp_path / "debug-reports.jsonl")
    )

    await service.handle_chat(
        ChatRequest(session_id="reload-debug-session", message="Please plan a Shanghai weekend trip")
    )
    report = service.debug_report("reload-debug-session")

    reloaded_service = build_test_service()
    reloaded_service.debug_report_store = reloaded_service.debug_report_store.__class__(
        path=str(tmp_path / "debug-reports.jsonl")
    )

    assert reloaded_service.debug_report("reload-debug-session").markdown == report.markdown
