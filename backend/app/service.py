from time import perf_counter
import asyncio
import json

from app.agent.debug_report_store import build_debug_report_store
from app.agent.evaluation_store import build_evaluation_store
from app.agent.intents import IntentAnalyzer
from app.agent.reliability import ReliabilityManager
from app.agent.scheduler import ToolScheduler
from app.agent.session import SessionManager
from app.agent.tasks import TaskDecomposer, TaskNode
from app.agent.tracing import TraceLogger, TraceTimer
from app.config import settings
from app.providers.llm import LLMProvider
from app.queue import TaskQueue
from app.schemas import (
    AsyncTaskResponse,
    AsyncTaskStatusResponse,
    ChatRequest,
    ChatResponse,
    DemoReadinessItem,
    DemoReadinessResponse,
    DebugReportResponse,
    EvaluationDashboardResponse,
    EvaluationRecord,
    EvaluationSummary,
    HumanScoreRequest,
    HumanScoreResponse,
    ProgressSnapshotResponse,
    ReplayEvent,
    ReadyStatusResponse,
    RuntimeStatusResponse,
    SessionSnapshot,
    SessionReplayResponse,
    TaskNodeModel,
    ToolItem,
    ToolRunRequest,
    ToolRunResponse,
)
from app.tools import CalendarTool, DealTool, FoodTool, ImageTool, NoteTool, RouteTool, SearchTool, ToolResult, WeatherTool


class AgentService:
    def __init__(self) -> None:
        self.intent_analyzer = IntentAnalyzer()
        self.task_decomposer = TaskDecomposer()
        self.scheduler = ToolScheduler()
        self.reliability = ReliabilityManager()
        self.sessions = SessionManager()
        self.task_queue = TaskQueue()
        self.llm_provider = LLMProvider()
        self.search_tool = SearchTool()
        self.calendar_tool = CalendarTool()
        self.weather_tool = WeatherTool()
        self.route_tool = RouteTool()
        self.food_tool = FoodTool()
        self.deal_tool = DealTool()
        self.image_tool = ImageTool()
        self.note_tool = NoteTool()
        self.evaluation_store = build_evaluation_store()
        self.debug_report_store = build_debug_report_store()
        self.latest_responses: dict[str, ChatResponse] = {}
        self.progress_snapshots: dict[str, ProgressSnapshotResponse] = {}
        self.tool_map = {
            self.search_tool.name: self.search_tool,
            self.calendar_tool.name: self.calendar_tool,
            self.weather_tool.name: self.weather_tool,
            self.route_tool.name: self.route_tool,
            self.food_tool.name: self.food_tool,
            self.deal_tool.name: self.deal_tool,
            self.image_tool.name: self.image_tool,
            self.note_tool.name: self.note_tool,
        }

    def tool_catalog(self) -> list[ToolItem]:
        return [
            ToolItem(
                name=tool.name,
                description=tool.description,
                category=tool.category,
            )
            for tool in self.tool_map.values()
        ]

    async def run_tool(self, payload: ToolRunRequest) -> ToolRunResponse:
        tool = self.tool_map.get(payload.tool_name)
        action = payload.action.strip()
        if tool is None:
            return ToolRunResponse(
                tool_name=payload.tool_name,
                action=action,
                status="error",
                output="",
                error=f"Unknown tool: {payload.tool_name}",
            )

        try:
            result = await self._dispatch_tool_run(tool, action, payload.params)
        except Exception as exc:
            return ToolRunResponse(
                tool_name=payload.tool_name,
                action=action,
                status="error",
                output="",
                error=str(exc),
            )

        return ToolRunResponse(
            tool_name=payload.tool_name,
            action=action,
            status="done",
            output=result.output,
            error=None,
        )

    async def _dispatch_tool_run(
        self,
        tool: object,
        action: str,
        params: dict[str, str | int | float | bool | None],
    ) -> ToolResult:
        if tool is self.calendar_tool:
            return await self.calendar_tool.run(
                action or "list_events",
                title=str(params.get("title") or ""),
                start=str(params.get("start") or ""),
                end=str(params.get("end") or ""),
                location=str(params.get("location") or ""),
                reminder_minutes=self._optional_int(params.get("reminder_minutes")),
                context=str(params.get("context") or ""),
            )

        query = str(params.get("query") or params.get("request") or params.get("content") or "")

        if tool is self.search_tool:
            return await self.search_tool.run(query)
        if tool is self.weather_tool:
            return await self.weather_tool.run(query)
        if tool is self.route_tool:
            return await self.route_tool.run(query)
        if tool is self.food_tool:
            return await self.food_tool.run(query)
        if tool is self.deal_tool:
            return await self.deal_tool.run(query)
        if tool is self.image_tool:
            return await self.image_tool.run(query)
        if tool is self.note_tool:
            return await self.note_tool.run(str(params.get("content") or query))

        raise ValueError("Tool is registered but has no manual dispatch handler")

    def _optional_int(self, value: object) -> int | None:
        if value is None or value == "":
            return None
        return int(value)

    def get_session(self, session_id: str) -> SessionSnapshot:
        return self.sessions.resume(session_id)

    def runtime_status(self) -> RuntimeStatusResponse:
        llm_ready = self.llm_provider.is_configured()
        search_provider = self.search_tool.search_provider.provider
        search_ready = search_provider == "mock" or self.search_tool.search_provider.is_configured()
        weather_provider = self.weather_tool.weather_provider.provider
        weather_ready = weather_provider == "mock" or self.weather_tool.weather_provider.is_configured()
        map_provider = self.route_tool.map_provider.provider
        map_ready = map_provider == "mock" or self.route_tool.map_provider.is_configured()
        session_backend = self.sessions.store.__class__.__name__.removesuffix("SessionStore").lower()
        session_ready = True
        if session_backend == "redis":
            session_ready = bool(getattr(self.sessions.store, "redis_url", ""))
        elif session_backend == "postgres":
            session_ready = bool(getattr(self.sessions.store, "database_url", ""))
        queue_mode = "celery" if self.task_queue.celery_app is not None else "inline"
        llm_message = (
            "OpenAI-compatible provider is configured."
            if llm_ready
            else "Using mock LLM fallback. Fill OPENAI_API_KEY and OPENAI_BASE_URL to enable real model calls."
        )
        if search_provider == "mock":
            search_message = "Search is using mock mode."
        elif search_ready:
            search_message = f"{search_provider} search is configured."
        else:
            search_message = (
                f"{search_provider} search was requested but is missing SEARCH_BASE_URL or the matching API key."
            )

        if weather_provider == "mock":
            weather_message = "Weather is using mock mode."
        elif weather_ready:
            weather_message = f"{weather_provider} weather is configured."
        else:
            weather_message = (
                f"{weather_provider} weather was requested but is missing WEATHER_BASE_URL or WEATHER_GEOCODING_URL."
            )

        if map_provider == "mock":
            map_message = "Map is using mock mode."
        elif map_ready:
            map_message = f"{map_provider} map provider is configured."
        else:
            map_message = f"{map_provider} map provider was requested but is missing the matching API key."

        if settings.session_backend == "memory":
            session_message = "Memory session persistence is active."
        elif settings.session_backend != session_backend:
            session_message = (
                f"{settings.session_backend} session persistence was requested but is missing configuration. "
                f"Falling back to {session_backend}."
            )
        else:
            session_message = f"{session_backend} session persistence is ready."

        if settings.use_celery and queue_mode != "celery":
            queue_message = "Celery was requested but broker settings are incomplete, so inline mode is active."
        elif queue_mode == "celery":
            queue_message = "Celery queue mode is active."
        else:
            queue_message = "Using inline task execution."

        if settings.enable_auth and settings.api_bearer_token:
            auth_message = "Bearer auth is enabled."
        elif settings.enable_auth:
            auth_message = "Auth is enabled but API_BEARER_TOKEN is missing."
        else:
            auth_message = "Auth is disabled for local development."

        return RuntimeStatusResponse(
            llm_provider="openai-compatible" if llm_ready else "mock",
            llm_ready=llm_ready,
            llm_message=llm_message,
            search_provider=search_provider,
            search_ready=search_ready,
            search_message=search_message,
            weather_provider=weather_provider,
            weather_ready=weather_ready,
            weather_message=weather_message,
            map_provider=map_provider,
            map_ready=map_ready,
            map_message=map_message,
            session_backend=session_backend,
            session_ready=session_ready,
            session_message=session_message,
            queue_mode=queue_mode,
            queue_message=queue_message,
            auth_enabled=settings.enable_auth,
            auth_message=auth_message,
        )

    def readiness_status(self) -> ReadyStatusResponse:
        checks = {
            "service": True,
            "search": settings.search_provider == "mock" or self.search_tool.search_provider.is_configured(),
            "weather": settings.weather_provider == "mock" or self.weather_tool.weather_provider.is_configured(),
            "map": settings.map_provider == "mock" or self.route_tool.map_provider.is_configured(),
            "session": settings.session_backend == "memory"
            or (settings.session_backend == "redis" and bool(settings.redis_url))
            or (settings.session_backend == "postgres" and bool(settings.database_url)),
            "queue": (not settings.use_celery) or bool(settings.celery_broker_url),
            "auth": (not settings.enable_auth) or bool(settings.api_bearer_token),
        }
        ready = all(checks.values())
        runtime = self.runtime_status()
        messages = [
            runtime.search_message,
            runtime.weather_message,
            runtime.map_message,
            runtime.session_message,
            runtime.queue_message,
            runtime.auth_message,
        ]
        return ReadyStatusResponse(ready=ready, checks=checks, messages=messages)

    def demo_readiness(self) -> DemoReadinessResponse:
        runtime = self.runtime_status()
        dashboard = self.evaluation_dashboard()
        tool_count = len(self.tool_catalog())
        has_debug_history = bool(self.latest_responses)
        observability_score = 0.75
        if dashboard.runs:
            observability_score += 0.1
        if has_debug_history:
            observability_score += 0.1

        items = [
            DemoReadinessItem(
                area="Agent workflow",
                status="ready",
                completion=0.92,
                summary="Intent analysis, DAG task decomposition, scheduling, retries, traces, and final synthesis are implemented.",
                next_step="Deepen LLM prompts and add more complex multi-step fixtures.",
            ),
            DemoReadinessItem(
                area="Tool coverage",
                status="ready" if tool_count >= 8 else "partial",
                completion=0.86 if tool_count >= 8 else 0.65,
                summary=f"{tool_count} tools are registered with manual tool-run support and deterministic fallbacks.",
                next_step="Connect live search, map, food, or deal provider credentials for production-grade data.",
            ),
            DemoReadinessItem(
                area="Observability",
                status="ready" if observability_score >= 0.85 else "partial",
                completion=min(round(observability_score, 2), 0.95),
                summary="Trace replay, live progress, evaluation dashboard, human scoring, and debug report export are available.",
                next_step="Add replay filters and richer step-level input/output inspection.",
            ),
            DemoReadinessItem(
                area="Frontend demo",
                status="ready",
                completion=0.88,
                summary="Chat, async queue status, tool catalog runner, DAG view, replay, session history, and evaluation panels are implemented.",
                next_step="Polish a guided demo mode and capture a walkthrough script.",
            ),
            DemoReadinessItem(
                area="Infrastructure",
                status="partial",
                completion=0.62 if runtime.queue_mode == "inline" else 0.78,
                summary=(
                    f"Session backend is {runtime.session_backend}, queue mode is {runtime.queue_mode}, "
                    f"search is {runtime.search_provider}, weather is {runtime.weather_provider}, "
                    f"auth enabled={runtime.auth_enabled}."
                ),
                next_step="Validate Docker Compose with Redis, PostgreSQL, and Celery on a machine with Docker available.",
            ),
        ]
        overall = round(sum(item.completion for item in items) / len(items), 2)
        return DemoReadinessResponse(overall_completion=overall, items=items)

    def evaluation_dashboard(self) -> EvaluationDashboardResponse:
        history = self.evaluation_store.list()
        runs = len(history)
        if not runs:
            return EvaluationDashboardResponse(
                runs=0,
                average_task_completion_rate=0.0,
                average_response_time_ms=0.0,
                average_tool_selection_accuracy=0.0,
                completed_tasks=0,
                total_tasks=0,
                tool_successes=0,
                tool_failures=0,
                trace_steps=0,
                retry_count=0,
                retry_rate=0.0,
                human_ratings=0,
                average_human_score=None,
                recent=[],
            )

        summaries = [record.summary for record in history]
        completed_tasks = sum(item.completed_tasks for item in summaries)
        total_tasks = sum(item.total_tasks for item in summaries)
        tool_successes = sum(item.tool_successes for item in summaries)
        tool_failures = sum(item.tool_failures for item in summaries)
        trace_steps = sum(item.trace_steps for item in summaries)
        retry_count = sum(item.retry_count for item in summaries)
        average_tool_selection_accuracy = round(
            sum(item.tool_selection_accuracy for item in summaries) / runs,
            2,
        )
        average_completion = round(
            sum(item.task_completion_rate for item in summaries) / runs,
            2,
        )
        average_response_time = round(
            sum(item.response_time_ms for item in summaries) / runs,
            2,
        )
        total_tool_calls = tool_successes + tool_failures
        retry_rate = round(retry_count / total_tool_calls, 2) if total_tool_calls else 0.0
        human_scores = [record.human_score for record in history if record.human_score is not None]
        average_human_score = round(sum(human_scores) / len(human_scores), 2) if human_scores else None

        return EvaluationDashboardResponse(
            runs=runs,
            average_task_completion_rate=average_completion,
            average_response_time_ms=average_response_time,
            average_tool_selection_accuracy=average_tool_selection_accuracy,
            completed_tasks=completed_tasks,
            total_tasks=total_tasks,
            tool_successes=tool_successes,
            tool_failures=tool_failures,
            trace_steps=trace_steps,
            retry_count=retry_count,
            retry_rate=retry_rate,
            human_ratings=len(human_scores),
            average_human_score=average_human_score,
            recent=history[-5:],
        )

    def score_human_evaluation(self, payload: HumanScoreRequest) -> HumanScoreResponse:
        note = payload.note.strip()
        self.evaluation_store.score_latest(payload.session_id, payload.score, note)
        return HumanScoreResponse(
            session_id=payload.session_id,
            score=payload.score,
            note=note,
        )

    def debug_report(self, session_id: str) -> DebugReportResponse:
        response = self.latest_responses.get(session_id)
        if response is not None:
            report = self._build_debug_report(response)
            self.debug_report_store.save(report)
            return report

        stored_report = self.debug_report_store.get(session_id)
        if stored_report is not None:
            return stored_report

        session = self.sessions.resume(session_id)
        markdown = "\n".join(
            [
                f"# LifeHelper Debug Report: {session_id}",
                "",
                "No completed agent run is available for this session yet.",
                "",
                f"- Messages in session: {len(session.messages)}",
                f"- Completed steps: {len(session.completed_steps)}",
            ]
        )
        return DebugReportResponse(session_id=session_id, markdown=markdown)

    def session_replay(self, session_id: str) -> SessionReplayResponse:
        response = self.latest_responses.get(session_id)
        if response is not None:
            report = self._build_debug_report(response)
            self.debug_report_store.save(report)
            return self._build_replay_response(report, available=True)

        stored_report = self.debug_report_store.get(session_id)
        if stored_report is not None:
            return self._build_replay_response(stored_report, available=bool(stored_report.replay_events))

        report = self.debug_report(session_id)
        return self._build_replay_response(report, available=False)

    def _build_debug_report(self, response: ChatResponse) -> DebugReportResponse:
        replay_events = self._build_replay_events(response)
        trace_lines = [
            f"{index}. `{step.step}` [{step.status}]"
            f"{f' via `{step.tool}`' if step.tool else ''}"
            f" ({step.duration_ms:.2f} ms): {step.detail}"
            for index, step in enumerate(response.trace, start=1)
        ]
        task_lines = [
            f"- `{task.id}` {task.title} using `{task.tool}`: {task.status}"
            for task in response.tasks
        ]
        error_lines = [f"- {error}" for error in response.errors] or ["- None"]
        markdown = "\n".join(
            [
                f"# LifeHelper Debug Report: {response.session_id}",
                "",
                "## Summary",
                "",
                f"- Intent: `{response.intent}`",
                f"- Tools used: {', '.join(response.tools_used) if response.tools_used else 'None'}",
                f"- Task completion: {response.evaluation.task_completion_rate:.0%}",
                f"- Tool successes: {response.evaluation.tool_successes}",
                f"- Tool failures: {response.evaluation.tool_failures}",
                f"- Trace steps: {response.evaluation.trace_steps}",
                f"- Retry count: {response.evaluation.retry_count}",
                f"- Response time: {response.evaluation.response_time_ms:.2f} ms",
                "",
                "## Final Answer",
                "",
                response.answer,
                "",
                "## Task Graph",
                "",
                *task_lines,
                "",
                "## Trace Replay",
                "",
                *trace_lines,
                "",
                "## Errors",
                "",
                *error_lines,
            ]
        )
        return DebugReportResponse(
            session_id=response.session_id,
            markdown=markdown,
            replay_events=replay_events,
            replay_tasks=response.tasks,
            final_answer=response.answer,
            errors=response.errors,
            evaluation=response.evaluation,
        )

    def _build_replay_events(self, response: ChatResponse) -> list[ReplayEvent]:
        events = [
            ReplayEvent(
                sequence=index,
                stage=step.step,
                title=self._replay_title(step.step, step.tool),
                detail=step.detail,
                status=step.status,
                task_id=step.task_id,
                tool=step.tool,
                started_at=step.started_at,
                duration_ms=step.duration_ms,
                error_category=step.error_category,
            )
            for index, step in enumerate(response.trace, start=1)
        ]

        if response.answer:
            events.append(
                ReplayEvent(
                    sequence=len(events) + 1,
                    stage="answer",
                    title="Final answer",
                    detail=response.answer,
                    status="done" if not response.errors else "partial",
                )
            )

        return events

    def _replay_title(self, stage: str, tool: str | None) -> str:
        if stage == "intent":
            return "Intent analysis"
        if stage == "task_graph":
            return "Task graph created"
        if stage == "tool" and tool:
            return f"Tool call: {tool}"
        if stage == "final":
            return "Answer synthesis"
        return stage.replace("_", " ").title()

    def _build_replay_response(
        self,
        report: DebugReportResponse,
        available: bool,
    ) -> SessionReplayResponse:
        return SessionReplayResponse(
            session_id=report.session_id,
            available=available,
            events=report.replay_events,
            tasks=report.replay_tasks,
            final_answer=report.final_answer,
            errors=report.errors,
            evaluation=report.evaluation,
            markdown=report.markdown,
        )

    def get_progress(self, session_id: str) -> ProgressSnapshotResponse:
        return self.progress_snapshots.get(session_id, ProgressSnapshotResponse(session_id=session_id))

    async def stream_progress(self, session_id: str, interval_seconds: float = 0.5):
        last_payload = ""

        while True:
            snapshot = self.get_progress(session_id)
            payload = snapshot.model_dump_json()
            if payload != last_payload:
                yield f"event: progress\ndata: {payload}\n\n"
                last_payload = payload

            if snapshot.status in {"completed", "partial", "failed"}:
                yield f"event: done\ndata: {json.dumps({'status': snapshot.status})}\n\n"
                break

            await asyncio.sleep(interval_seconds)

    def prime_progress(self, session_id: str, status: str = "running", current_step: str = "queued") -> None:
        self.progress_snapshots[session_id] = ProgressSnapshotResponse(
            session_id=session_id,
            status=status,
            current_step=current_step,
        )

    async def submit_chat_task(self, payload: ChatRequest) -> AsyncTaskResponse:
        self.prime_progress(payload.session_id)

        async def runner() -> dict:
            result = await self.handle_chat(payload)
            return result.model_dump()

        queue_result = await self.task_queue.run_or_enqueue(
            runner,
            "chat",
            payload.model_dump(),
        )
        return AsyncTaskResponse(
            task_id=queue_result.task_id or "inline:chat",
            status="completed" if queue_result.mode == "inline" else "queued",
            mode=queue_result.mode,
        )

    def get_task_status(self, task_id: str) -> AsyncTaskStatusResponse:
        queue_result = self.task_queue.get_task_status(task_id)
        status = "pending"
        result_payload = queue_result.result if isinstance(queue_result.result, dict) else None

        if queue_result.mode == "inline":
            status = "completed" if result_payload is not None else "pending"
        elif queue_result.mode == "celery" and isinstance(queue_result.result, dict):
            state = str(queue_result.result.get("state", "pending")).lower()
            payload = queue_result.result.get("payload")
            if state == "success":
                status = "completed"
                result_payload = payload if isinstance(payload, dict) else None
            elif state in {"failure", "revoked"}:
                status = "failed"
                result_payload = {"state": state, "payload": payload}
            elif state in {"started", "retry"}:
                status = "running"
                result_payload = {"state": state}
            else:
                status = "pending"
                result_payload = {"state": state}
        elif queue_result.mode == "unknown":
            status = "missing"
            result_payload = {"message": "Task id was not found in the active queue backend."}

        return AsyncTaskStatusResponse(
            task_id=task_id,
            status=status,
            result=result_payload,
        )

    async def handle_chat(self, payload: ChatRequest) -> ChatResponse:
        started_at = perf_counter()
        session = self.sessions.resume(payload.session_id)
        trace = TraceLogger()
        tools_used: list[str] = []
        errors: list[str] = []
        context_outputs: dict[str, str] = {}
        completed_steps: list[str] = []
        pending_steps: list[str] = []
        scheduled_tasks: list[TaskNode] = []
        failed_task_ids: set[str] = set()
        retry_count = 0

        def update_progress(status: str, current_step: str, current_tool: str | None = None) -> None:
            progress_tasks = [
                TaskNodeModel(
                    id=task.id,
                    title=task.title,
                    tool=task.tool,
                    depends_on=task.depends_on,
                    status=(
                        "partial"
                        if task.id in failed_task_ids
                        else "done"
                        if task.id in completed_steps
                        else "running"
                        if task.id == current_step
                        else "pending"
                    ),
                )
                for task in scheduled_tasks
            ]
            self.progress_snapshots[payload.session_id] = ProgressSnapshotResponse(
                session_id=payload.session_id,
                status=status,
                current_step=current_step,
                current_tool=current_tool,
                completed_steps=completed_steps,
                pending_steps=pending_steps,
                errors=errors,
                tasks=progress_tasks,
                trace_tail=trace.export()[-5:],
            )

        intent_timer = TraceTimer()
        intent_result = self.intent_analyzer.analyze(payload.message)
        trace.add(
            "intent",
            f"Detected intent '{intent_result.category}' with confidence {intent_result.confidence:.2f}",
            "done",
            started_at=intent_timer.started_at,
            duration_ms=intent_timer.elapsed_ms(),
        )
        completed_steps.append("intent")
        update_progress("running", "intent")

        task_graph_timer = TraceTimer()
        tasks = self.task_decomposer.decompose(intent_result.category)
        scheduled_tasks = self.scheduler.schedule(tasks)
        pending_steps = [task.id for task in scheduled_tasks]
        trace.add(
            "task_graph",
            f"Created and scheduled {len(scheduled_tasks)} task node(s)",
            "done",
            started_at=task_graph_timer.started_at,
            duration_ms=task_graph_timer.elapsed_ms(),
        )
        completed_steps.append("task_graph")
        update_progress("running", "task_graph")

        for task in scheduled_tasks:
            update_progress("running", task.id, task.tool)
            tool_timer = TraceTimer()

            async def runner() -> object:
                if task.tool == self.search_tool.name:
                    return await self.search_tool.run(payload.message)
                if task.tool == self.calendar_tool.name:
                    prior = self._dependency_context(task.depends_on, context_outputs) or payload.message
                    return await self.calendar_tool.run("draft_plan", context=prior)
                if task.tool == self.weather_tool.name:
                    return await self.weather_tool.run(payload.message)
                if task.tool == self.route_tool.name:
                    return await self.route_tool.run(payload.message)
                if task.tool == self.food_tool.name:
                    return await self.food_tool.run(payload.message)
                if task.tool == self.deal_tool.name:
                    return await self.deal_tool.run(payload.message)
                if task.tool == self.image_tool.name:
                    return await self.image_tool.run(payload.message)
                prior = context_outputs.get(task.depends_on[-1], payload.message) if task.depends_on else payload.message
                return await self.note_tool.run(prior)

            result, attempts, error_category = await self.reliability.execute_with_retry(
                task.tool,
                runner,
            )
            retry_count += self.reliability.last_retry_count
            tools_used.append(task.tool)

            if isinstance(result, dict) and "error" in result:
                errors.append(result["error"])
                failed_task_ids.add(task.id)
                trace.add(
                    "tool",
                    f"Tool failed after {attempts} attempts: {result['error']}",
                    "error",
                    task_id=task.id,
                    tool=task.tool,
                    error_category=error_category,
                    started_at=tool_timer.started_at,
                    duration_ms=tool_timer.elapsed_ms(),
                )
                if task.id in pending_steps:
                    pending_steps.remove(task.id)
                completed_steps.append(task.id)
                update_progress("running", task.id, task.tool)
                continue

            context_outputs[task.id] = result.output
            if task.id in pending_steps:
                pending_steps.remove(task.id)
            completed_steps.append(task.id)
            trace.add(
                "tool",
                f"{result.output} (attempts: {attempts})",
                "done",
                task_id=task.id,
                tool=task.tool,
                started_at=tool_timer.started_at,
                duration_ms=tool_timer.elapsed_ms(),
            )
            update_progress("running", task.id, task.tool)

        final_timer = TraceTimer()
        final_answer = await self._compose_answer(
            intent_result.category,
            context_outputs,
            payload.message,
            errors,
        )
        trace.add(
            "final",
            "Final answer assembled",
            "done",
            started_at=final_timer.started_at,
            duration_ms=final_timer.elapsed_ms(),
        )
        completed_steps.append("final")

        updated_session = SessionSnapshot(
            session_id=session.session_id,
            last_intent=intent_result.category,
            messages=[*session.messages, payload.message],
            completed_steps=[*session.completed_steps, *[task.id for task in scheduled_tasks]],
            timeline=[*session.timeline, "intent", *[task.id for task in scheduled_tasks], "final"],
        )
        self.sessions.save(updated_session)
        task_models = [
            TaskNodeModel(
                id=task.id,
                title=task.title,
                tool=task.tool,
                depends_on=task.depends_on,
                status="done" if task.id in context_outputs or not errors else "partial",
            )
            for task in scheduled_tasks
        ]
        trace_steps = trace.export()
        response_time_ms = round((perf_counter() - started_at) * 1000, 2)
        evaluation = self._build_evaluation(
            task_models,
            tools_used,
            errors,
            trace_steps,
            retry_count,
            response_time_ms,
        )
        self._record_evaluation(payload.session_id, evaluation)

        response = ChatResponse(
            session_id=payload.session_id,
            answer=final_answer,
            intent=intent_result.category,
            trace=trace_steps,
            tools_used=tools_used,
            tasks=task_models,
            session=updated_session,
            errors=errors,
            evaluation=evaluation,
        )
        self.latest_responses[payload.session_id] = response
        self.debug_report_store.save(self._build_debug_report(response))
        update_progress("completed" if not errors else "partial", "final")
        return response

    def _build_evaluation(
        self,
        tasks: list[TaskNodeModel],
        tools_used: list[str],
        errors: list[str],
        trace_steps: list[object],
        retry_count: int = 0,
        response_time_ms: float = 0.0,
    ) -> EvaluationSummary:
        completed_tasks = len([task for task in tasks if task.status == "done"])
        total_tasks = len(tasks)
        completion_rate = round(completed_tasks / total_tasks, 2) if total_tasks else 0.0
        tool_failures = len(errors)
        recommended_tools = {task.tool for task in tasks}
        tool_selection_accuracy = (
            round(len(set(tools_used) & recommended_tools) / len(recommended_tools), 2)
            if recommended_tools
            else 0.0
        )
        return EvaluationSummary(
            task_completion_rate=completion_rate,
            completed_tasks=completed_tasks,
            total_tasks=total_tasks,
            tool_successes=max(len(tools_used) - tool_failures, 0),
            tool_failures=tool_failures,
            tool_selection_accuracy=tool_selection_accuracy,
            trace_steps=len(trace_steps),
            retry_count=retry_count,
            response_time_ms=response_time_ms,
        )

    def _record_evaluation(self, session_id: str, evaluation: EvaluationSummary) -> EvaluationRecord:
        return self.evaluation_store.add(session_id, evaluation)

    async def _compose_answer(
        self,
        intent: str,
        outputs: dict[str, str],
        original_message: str,
        errors: list[str],
    ) -> str:
        evidence_context = "\n".join(f"[{key}]\n{value}" for key, value in outputs.items())
        if not evidence_context:
            evidence_context = f"[user_request]\n{original_message}"
        context = (
            "Answer strictly from the evidence below. Do not invent live facts, places, prices, times, "
            "traffic, weather, opening hours, or coupons that are not present in the evidence. "
            "If evidence is fallback or incomplete, say so explicitly and give a verification step.\n\n"
            f"Evidence:\n{evidence_context}"
        )
        final_answer = await self.llm_provider.compose_final_answer(intent, original_message, context)
        evidence_lines = [
            "",
            "Evidence used:",
            *[f"- {key}" for key in outputs],
        ]
        if errors:
            evidence_lines.extend(["Limitations:", *[f"- {error}" for error in errors]])
        return f"{final_answer}\n{chr(10).join(evidence_lines)}"

    def _dependency_context(self, dependencies: list[str], outputs: dict[str, str]) -> str:
        return "\n".join(
            f"{dependency}: {outputs[dependency]}"
            for dependency in dependencies
            if dependency in outputs
        )


agent_service = AgentService()
