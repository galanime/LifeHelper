from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.auth import AuthDependency
from app.schemas import (
    AsyncChatRequest,
    AsyncTaskResponse,
    AsyncTaskStatusResponse,
    ChatRequest,
    ChatResponse,
    DemoReadinessResponse,
    DebugReportResponse,
    EvaluationDashboardResponse,
    HumanScoreRequest,
    HumanScoreResponse,
    ProgressSnapshotResponse,
    ReadyStatusResponse,
    RuntimeStatusResponse,
    SessionReplayResponse,
    SessionSnapshot,
    ToolCatalogResponse,
    ToolRunRequest,
    ToolRunResponse,
)
from app.service import agent_service


router = APIRouter(prefix="/api")


@router.get("/tools", response_model=ToolCatalogResponse)
async def list_tools(auth: None = AuthDependency) -> ToolCatalogResponse:
    return ToolCatalogResponse(tools=agent_service.tool_catalog())


@router.post("/tools/run", response_model=ToolRunResponse)
async def run_tool(payload: ToolRunRequest, auth: None = AuthDependency) -> ToolRunResponse:
    return await agent_service.run_tool(payload)


@router.get("/sessions/{session_id}", response_model=SessionSnapshot)
async def get_session(session_id: str, auth: None = AuthDependency) -> SessionSnapshot:
    return agent_service.get_session(session_id)


@router.get("/sessions/{session_id}/debug-report", response_model=DebugReportResponse)
async def get_debug_report(session_id: str, auth: None = AuthDependency) -> DebugReportResponse:
    return agent_service.debug_report(session_id)


@router.get("/sessions/{session_id}/replay", response_model=SessionReplayResponse)
async def get_session_replay(session_id: str, auth: None = AuthDependency) -> SessionReplayResponse:
    return agent_service.session_replay(session_id)


@router.get("/sessions/{session_id}/progress", response_model=ProgressSnapshotResponse)
async def get_progress(session_id: str, auth: None = AuthDependency) -> ProgressSnapshotResponse:
    return agent_service.get_progress(session_id)


@router.get("/sessions/{session_id}/progress/stream")
async def stream_progress(session_id: str, auth: None = AuthDependency) -> StreamingResponse:
    return StreamingResponse(
        agent_service.stream_progress(session_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/runtime", response_model=RuntimeStatusResponse)
async def get_runtime_status(auth: None = AuthDependency) -> RuntimeStatusResponse:
    return agent_service.runtime_status()


@router.get("/ready", response_model=ReadyStatusResponse)
async def get_readiness_status(auth: None = AuthDependency) -> ReadyStatusResponse:
    return agent_service.readiness_status()


@router.get("/demo-readiness", response_model=DemoReadinessResponse)
async def get_demo_readiness(auth: None = AuthDependency) -> DemoReadinessResponse:
    return agent_service.demo_readiness()


@router.get("/evaluations", response_model=EvaluationDashboardResponse)
async def get_evaluations(auth: None = AuthDependency) -> EvaluationDashboardResponse:
    return agent_service.evaluation_dashboard()


@router.post("/evaluations/human-score", response_model=HumanScoreResponse)
async def score_human_evaluation(payload: HumanScoreRequest, auth: None = AuthDependency) -> HumanScoreResponse:
    return agent_service.score_human_evaluation(payload)


@router.post("/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest, auth: None = AuthDependency) -> ChatResponse:
    return await agent_service.handle_chat(payload)


@router.post("/chat/async", response_model=AsyncTaskResponse)
async def submit_chat_async(
    payload: AsyncChatRequest,
    auth: None = AuthDependency,
) -> AsyncTaskResponse:
    return await agent_service.submit_chat_task(ChatRequest(**payload.model_dump()))


@router.get("/tasks/{task_id}", response_model=AsyncTaskStatusResponse)
async def get_task_status(task_id: str, auth: None = AuthDependency) -> AsyncTaskStatusResponse:
    return agent_service.get_task_status(task_id)
