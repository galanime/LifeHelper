from pydantic import BaseModel, Field, field_validator


class ChatRequestBase(BaseModel):
    session_id: str = Field(default="demo-session")
    message: str

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("message must not be blank")
        return value.strip()


class ChatRequest(ChatRequestBase):
    pass


class AsyncChatRequest(ChatRequestBase):
    pass


class ToolItem(BaseModel):
    name: str
    description: str
    status: str = "ready"
    category: str = "general"


class TaskNodeModel(BaseModel):
    id: str
    title: str
    tool: str
    depends_on: list[str] = Field(default_factory=list)
    status: str = "pending"


class TraceStep(BaseModel):
    step: str
    detail: str
    task_id: str | None = None
    tool: str | None = None
    status: str
    error_category: str | None = None
    started_at: str | None = None
    duration_ms: float = 0.0


class SessionSnapshot(BaseModel):
    session_id: str
    last_intent: str | None = None
    messages: list[str] = Field(default_factory=list)
    completed_steps: list[str] = Field(default_factory=list)
    timeline: list[str] = Field(default_factory=list)


class EvaluationSummary(BaseModel):
    task_completion_rate: float
    completed_tasks: int
    total_tasks: int
    tool_successes: int
    tool_failures: int
    tool_selection_accuracy: float = 0.0
    trace_steps: int
    retry_count: int = 0
    response_time_ms: float = 0.0


class EvaluationRecord(BaseModel):
    session_id: str
    timestamp: str
    summary: EvaluationSummary
    human_score: int | None = Field(default=None, ge=1, le=5)
    human_note: str | None = None


class EvaluationDashboardResponse(BaseModel):
    runs: int
    average_task_completion_rate: float
    average_response_time_ms: float
    average_tool_selection_accuracy: float = 0.0
    completed_tasks: int
    total_tasks: int
    tool_successes: int
    tool_failures: int
    trace_steps: int
    retry_count: int
    retry_rate: float
    human_ratings: int
    average_human_score: float | None = None
    recent: list[EvaluationRecord] = Field(default_factory=list)


class HumanScoreRequest(BaseModel):
    session_id: str
    score: int = Field(ge=1, le=5)
    note: str = ""


class HumanScoreResponse(BaseModel):
    session_id: str
    score: int
    note: str = ""


class ReplayEvent(BaseModel):
    sequence: int
    stage: str
    title: str
    detail: str
    status: str
    task_id: str | None = None
    tool: str | None = None
    started_at: str | None = None
    duration_ms: float = 0.0
    error_category: str | None = None


class DebugReportResponse(BaseModel):
    session_id: str
    markdown: str
    replay_events: list[ReplayEvent] = Field(default_factory=list)
    replay_tasks: list[TaskNodeModel] = Field(default_factory=list)
    final_answer: str = ""
    errors: list[str] = Field(default_factory=list)
    evaluation: EvaluationSummary | None = None


class SessionReplayResponse(BaseModel):
    session_id: str
    available: bool = False
    events: list[ReplayEvent] = Field(default_factory=list)
    tasks: list[TaskNodeModel] = Field(default_factory=list)
    final_answer: str = ""
    errors: list[str] = Field(default_factory=list)
    evaluation: EvaluationSummary | None = None
    markdown: str = ""


class ProgressSnapshotResponse(BaseModel):
    session_id: str
    status: str = "idle"
    current_step: str = "waiting"
    current_tool: str | None = None
    completed_steps: list[str] = Field(default_factory=list)
    pending_steps: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    tasks: list[TaskNodeModel] = Field(default_factory=list)
    trace_tail: list[TraceStep] = Field(default_factory=list)


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    intent: str
    trace: list[TraceStep]
    tools_used: list[str]
    tasks: list[TaskNodeModel]
    session: SessionSnapshot
    errors: list[str] = Field(default_factory=list)
    evaluation: EvaluationSummary


class AsyncTaskResponse(BaseModel):
    task_id: str
    status: str
    mode: str


class AsyncTaskStatusResponse(BaseModel):
    task_id: str
    status: str
    result: dict | None = None


class RuntimeStatusResponse(BaseModel):
    llm_provider: str
    llm_ready: bool
    llm_message: str
    search_provider: str
    search_ready: bool
    search_message: str
    weather_provider: str
    weather_ready: bool
    weather_message: str
    map_provider: str
    map_ready: bool
    map_message: str
    session_backend: str
    session_ready: bool
    session_message: str
    queue_mode: str
    queue_message: str
    auth_enabled: bool
    auth_message: str


class ReadyStatusResponse(BaseModel):
    ready: bool
    checks: dict[str, bool]
    messages: list[str] = Field(default_factory=list)


class DemoReadinessItem(BaseModel):
    area: str
    status: str
    completion: float
    summary: str
    next_step: str = ""


class DemoReadinessResponse(BaseModel):
    overall_completion: float
    items: list[DemoReadinessItem] = Field(default_factory=list)


class ToolCatalogResponse(BaseModel):
    tools: list[ToolItem]


class ToolRunRequest(BaseModel):
    tool_name: str
    action: str = ""
    params: dict[str, str | int | float | bool | None] = Field(default_factory=dict)


class ToolRunResponse(BaseModel):
    tool_name: str
    action: str
    status: str
    output: str
    error: str | None = None
