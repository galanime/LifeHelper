import type {
  AsyncTaskResponse,
  AsyncTaskStatusResponse,
  ChatResponse,
  DemoReadiness,
  DebugReportResponse,
  EvaluationDashboard,
  HumanScoreResponse,
  ProgressSnapshot,
  ReadyStatus,
  RuntimeStatus,
  SessionReplay,
  SessionSnapshot,
  ToolCatalogResponse,
  ToolRunRequest,
  ToolRunResponse,
} from "./types";

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:8000/api";
const API_BEARER_TOKEN = import.meta.env.VITE_API_BEARER_TOKEN ?? "";

function buildHeaders(extraHeaders: HeadersInit = {}): HeadersInit {
  const headers = new Headers(extraHeaders);

  if (API_BEARER_TOKEN) {
    headers.set("Authorization", `Bearer ${API_BEARER_TOKEN}`);
  }

  return headers;
}

async function parseError(response: Response, label: string): Promise<Error> {
  let detail = "";

  try {
    const payload = (await response.json()) as { detail?: unknown };
    detail = typeof payload.detail === "string" ? `: ${payload.detail}` : "";
  } catch {
    detail = "";
  }

  return new Error(`${label} failed with status ${response.status}${detail}`);
}

export function subscribeProgressStream(
  sessionId: string,
  onProgress: (snapshot: ProgressSnapshot) => void,
  onError: (error: Error) => void,
): AbortController {
  const controller = new AbortController();

  async function connect() {
    try {
      const response = await fetch(`${API_BASE}/sessions/${sessionId}/progress/stream`, {
        headers: buildHeaders({ Accept: "text/event-stream" }),
        signal: controller.signal,
      });

      if (!response.ok) {
        throw await parseError(response, "Progress stream request");
      }

      if (!response.body) {
        throw new Error("Progress stream is not readable in this browser");
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (!controller.signal.aborted) {
        const { done, value } = await reader.read();

        if (done) {
          break;
        }

        buffer += decoder.decode(value, { stream: true });
        const events = buffer.split("\n\n");
        buffer = events.pop() ?? "";

        for (const event of events) {
          const dataLine = event
            .split("\n")
            .find((line) => line.startsWith("data: "));

          if (!dataLine) {
            continue;
          }

          const payload = dataLine.slice("data: ".length);
          try {
            const parsed = JSON.parse(payload) as Partial<ProgressSnapshot>;
            if (parsed.session_id && parsed.status && parsed.current_step) {
              onProgress(parsed as ProgressSnapshot);
            }
          } catch {
            // Ignore malformed stream chunks and keep listening.
          }
        }
      }
    } catch (err) {
      if (!controller.signal.aborted) {
        onError(err instanceof Error ? err : new Error("Progress stream failed"));
      }
    }
  }

  void connect();
  return controller;
}

export async function sendChatMessage(message: string, sessionId: string): Promise<ChatResponse> {
  const response = await fetch(`${API_BASE}/chat`, {
    method: "POST",
    headers: buildHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify({ session_id: sessionId, message }),
  });

  if (!response.ok) {
    throw await parseError(response, "Chat request");
  }

  return (await response.json()) as ChatResponse;
}

export async function submitChatMessageAsync(
  message: string,
  sessionId: string,
): Promise<AsyncTaskResponse> {
  const response = await fetch(`${API_BASE}/chat/async`, {
    method: "POST",
    headers: buildHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify({ session_id: sessionId, message }),
  });

  if (!response.ok) {
    throw await parseError(response, "Async chat request");
  }

  return (await response.json()) as AsyncTaskResponse;
}

export async function fetchTaskStatus(taskId: string): Promise<AsyncTaskStatusResponse> {
  const response = await fetch(`${API_BASE}/tasks/${taskId}`, {
    headers: buildHeaders(),
  });

  if (!response.ok) {
    throw await parseError(response, "Task status request");
  }

  return (await response.json()) as AsyncTaskStatusResponse;
}

export async function fetchSession(sessionId: string): Promise<SessionSnapshot> {
  const response = await fetch(`${API_BASE}/sessions/${sessionId}`, {
    headers: buildHeaders(),
  });

  if (!response.ok) {
    throw await parseError(response, "Session request");
  }

  return (await response.json()) as SessionSnapshot;
}

export async function fetchDebugReport(sessionId: string): Promise<DebugReportResponse> {
  const response = await fetch(`${API_BASE}/sessions/${sessionId}/debug-report`, {
    headers: buildHeaders(),
  });

  if (!response.ok) {
    throw await parseError(response, "Debug report request");
  }

  return (await response.json()) as DebugReportResponse;
}

export async function fetchSessionReplay(sessionId: string): Promise<SessionReplay> {
  const response = await fetch(`${API_BASE}/sessions/${sessionId}/replay`, {
    headers: buildHeaders(),
  });

  if (!response.ok) {
    throw await parseError(response, "Session replay request");
  }

  return (await response.json()) as SessionReplay;
}

export async function fetchProgress(sessionId: string): Promise<ProgressSnapshot> {
  const response = await fetch(`${API_BASE}/sessions/${sessionId}/progress`, {
    headers: buildHeaders(),
  });

  if (!response.ok) {
    throw await parseError(response, "Progress snapshot request");
  }

  return (await response.json()) as ProgressSnapshot;
}

export async function fetchRuntimeStatus(): Promise<RuntimeStatus> {
  const response = await fetch(`${API_BASE}/runtime`, {
    headers: buildHeaders(),
  });

  if (!response.ok) {
    throw await parseError(response, "Runtime status request");
  }

  return (await response.json()) as RuntimeStatus;
}

export async function fetchReadyStatus(): Promise<ReadyStatus> {
  const response = await fetch(`${API_BASE}/ready`, {
    headers: buildHeaders(),
  });

  if (!response.ok) {
    throw await parseError(response, "Ready status request");
  }

  return (await response.json()) as ReadyStatus;
}

export async function fetchDemoReadiness(): Promise<DemoReadiness> {
  const response = await fetch(`${API_BASE}/demo-readiness`, {
    headers: buildHeaders(),
  });

  if (!response.ok) {
    throw await parseError(response, "Demo readiness request");
  }

  return (await response.json()) as DemoReadiness;
}

export async function fetchEvaluations(): Promise<EvaluationDashboard> {
  const response = await fetch(`${API_BASE}/evaluations`, {
    headers: buildHeaders(),
  });

  if (!response.ok) {
    throw await parseError(response, "Evaluation dashboard request");
  }

  return (await response.json()) as EvaluationDashboard;
}

export async function submitHumanScore(
  sessionId: string,
  score: number,
  note = "",
): Promise<HumanScoreResponse> {
  const response = await fetch(`${API_BASE}/evaluations/human-score`, {
    method: "POST",
    headers: buildHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify({ session_id: sessionId, score, note }),
  });

  if (!response.ok) {
    throw await parseError(response, "Human score request");
  }

  return (await response.json()) as HumanScoreResponse;
}

export async function fetchTools(): Promise<ToolCatalogResponse> {
  const response = await fetch(`${API_BASE}/tools`, {
    headers: buildHeaders(),
  });

  if (!response.ok) {
    throw await parseError(response, "Tool request");
  }

  return (await response.json()) as ToolCatalogResponse;
}

export async function runTool(payload: ToolRunRequest): Promise<ToolRunResponse> {
  const response = await fetch(`${API_BASE}/tools/run`, {
    method: "POST",
    headers: buildHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw await parseError(response, "Tool run request");
  }

  return (await response.json()) as ToolRunResponse;
}
