export type TraceStep = {
  step: string;
  detail: string;
  task_id?: string | null;
  tool?: string | null;
  status: string;
  error_category?: string | null;
  started_at?: string | null;
  duration_ms: number;
};

export type ToolItem = {
  name: string;
  description: string;
  status: string;
  category: string;
};

export type TaskNode = {
  id: string;
  title: string;
  tool: string;
  depends_on: string[];
  status: string;
};

export type SessionSnapshot = {
  session_id: string;
  last_intent?: string | null;
  messages: string[];
  completed_steps: string[];
  timeline?: string[];
};

export type EvaluationSummary = {
  task_completion_rate: number;
  completed_tasks: number;
  total_tasks: number;
  tool_successes: number;
  tool_failures: number;
  tool_selection_accuracy: number;
  trace_steps: number;
  retry_count: number;
  response_time_ms: number;
};

export type EvaluationRecord = {
  session_id: string;
  timestamp: string;
  summary: EvaluationSummary;
  human_score?: number | null;
  human_note?: string | null;
};

export type ChatResponse = {
  session_id: string;
  answer: string;
  intent: string;
  trace: TraceStep[];
  tools_used: string[];
  tasks: TaskNode[];
  session: SessionSnapshot;
  errors?: string[];
  evaluation: EvaluationSummary;
};

export type EvaluationDashboard = {
  runs: number;
  average_task_completion_rate: number;
  average_response_time_ms: number;
  average_tool_selection_accuracy: number;
  completed_tasks: number;
  total_tasks: number;
  tool_successes: number;
  tool_failures: number;
  trace_steps: number;
  retry_count: number;
  retry_rate: number;
  human_ratings: number;
  average_human_score?: number | null;
  recent: EvaluationRecord[];
};

export type DemoReadinessItem = {
  area: string;
  status: "ready" | "partial" | "missing";
  completion: number;
  summary: string;
  next_step: string;
};

export type DemoReadiness = {
  overall_completion: number;
  items: DemoReadinessItem[];
};

export type HumanScoreResponse = {
  session_id: string;
  score: number;
  note: string;
};

export type DebugReportResponse = {
  session_id: string;
  markdown: string;
  replay_events: ReplayEvent[];
  replay_tasks: TaskNode[];
  final_answer: string;
  errors: string[];
  evaluation?: EvaluationSummary | null;
};

export type ReplayEvent = {
  sequence: number;
  stage: string;
  title: string;
  detail: string;
  status: string;
  task_id?: string | null;
  tool?: string | null;
  started_at?: string | null;
  duration_ms: number;
  error_category?: string | null;
};

export type SessionReplay = {
  session_id: string;
  available: boolean;
  events: ReplayEvent[];
  tasks: TaskNode[];
  final_answer: string;
  errors: string[];
  evaluation?: EvaluationSummary | null;
  markdown: string;
};

export type ProgressSnapshot = {
  session_id: string;
  status: "idle" | "running" | "completed" | "partial" | "failed";
  current_step: string;
  current_tool?: string | null;
  completed_steps: string[];
  pending_steps: string[];
  errors: string[];
  tasks: TaskNode[];
  trace_tail: TraceStep[];
};

export type AsyncTaskResponse = {
  task_id: string;
  status: string;
  mode: string;
};

export type AsyncTaskStatusResponse = {
  task_id: string;
  status: string;
  result: ChatResponse | null | Record<string, unknown>;
};

export type QueueState = {
  taskId: string | null;
  mode: "idle" | "inline" | "celery";
  status: "idle" | "queued" | "running" | "completed" | "failed" | "missing";
  lastUpdate: string | null;
};

export type RuntimeStatus = {
  llm_provider: string;
  llm_ready: boolean;
  llm_message: string;
  search_provider: string;
  search_ready: boolean;
  search_message: string;
  weather_provider: string;
  weather_ready: boolean;
  weather_message: string;
  map_provider: string;
  map_ready: boolean;
  map_message: string;
  session_backend: string;
  session_ready: boolean;
  session_message: string;
  queue_mode: string;
  queue_message: string;
  auth_enabled: boolean;
  auth_message: string;
};

export type ReadyStatus = {
  ready: boolean;
  checks: Record<string, boolean>;
  messages: string[];
};

export type ToolCatalogResponse = {
  tools: ToolItem[];
};

export type ToolRunRequest = {
  tool_name: string;
  action: string;
  params: Record<string, string | number | boolean | null>;
};

export type ToolRunResponse = {
  tool_name: string;
  action: string;
  status: "done" | "error";
  output: string;
  error?: string | null;
};
