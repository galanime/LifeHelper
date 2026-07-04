import { useEffect, useRef, useState } from "react";

import {
  fetchDemoReadiness,
  fetchEvaluations,
  fetchProgress,
  fetchReadyStatus,
  fetchRuntimeStatus,
  fetchSession,
  fetchTaskStatus,
  fetchTools,
  subscribeProgressStream,
  submitChatMessageAsync,
} from "../lib/api";
import type {
  ChatResponse,
  DemoReadiness,
  EvaluationDashboard,
  ProgressSnapshot,
  QueueState,
  ReadyStatus,
  RuntimeStatus,
  SessionSnapshot,
  ToolItem,
} from "../lib/types";

const DEFAULT_SESSION_ID = "demo-session";
const POLL_INTERVAL_MS = 1500;

function isChatResponse(value: unknown): value is ChatResponse {
  if (!value || typeof value !== "object") {
    return false;
  }

  const payload = value as Record<string, unknown>;
  return (
    typeof payload.answer === "string" &&
    typeof payload.intent === "string" &&
    typeof payload.session_id === "string"
  );
}

export function useAgent() {
  const [message, setMessage] = useState(
    "Please plan a one day Shanghai weekend trip and turn it into an organized answer."
  );
  const [result, setResult] = useState<ChatResponse | null>(null);
  const [session, setSession] = useState<SessionSnapshot | null>(null);
  const [tools, setTools] = useState<ToolItem[]>([]);
  const [runtimeStatus, setRuntimeStatus] = useState<RuntimeStatus | null>(null);
  const [readyStatus, setReadyStatus] = useState<ReadyStatus | null>(null);
  const [evaluationDashboard, setEvaluationDashboard] = useState<EvaluationDashboard | null>(null);
  const [demoReadiness, setDemoReadiness] = useState<DemoReadiness | null>(null);
  const [progressSnapshot, setProgressSnapshot] = useState<ProgressSnapshot | null>(null);
  const [loading, setLoading] = useState(false);
  const [bootLoading, setBootLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [queueState, setQueueState] = useState<QueueState>({
    taskId: null,
    mode: "idle",
    status: "idle",
    lastUpdate: null,
  });
  const pollingTimerRef = useRef<number | null>(null);
  const progressStreamRef = useRef<AbortController | null>(null);

  const clearPollingTimer = () => {
    if (pollingTimerRef.current !== null) {
      window.clearTimeout(pollingTimerRef.current);
      pollingTimerRef.current = null;
    }
  };

  const closeProgressStream = () => {
    progressStreamRef.current?.abort();
    progressStreamRef.current = null;
  };

  const openProgressStream = (sessionId: string) => {
    closeProgressStream();
    progressStreamRef.current = subscribeProgressStream(
      sessionId,
      (snapshot) => {
        setProgressSnapshot(snapshot);
        if (snapshot.status === "completed" || snapshot.status === "partial" || snapshot.status === "failed") {
          closeProgressStream();
        }
      },
      () => {
        closeProgressStream();
      }
    );
  };

  const syncProgress = async (sessionId: string) => {
    const latestProgress = await fetchProgress(sessionId);
    setProgressSnapshot(latestProgress);
  };

  useEffect(() => {
    let disposed = false;

    async function bootstrap() {
      try {
        const [
          toolCatalog,
          currentSession,
          currentRuntime,
          currentReady,
          currentEvaluations,
          currentProgress,
          currentDemoReadiness,
        ] =
          await Promise.all([
            fetchTools(),
            fetchSession(DEFAULT_SESSION_ID),
            fetchRuntimeStatus(),
            fetchReadyStatus(),
            fetchEvaluations(),
            fetchProgress(DEFAULT_SESSION_ID),
            fetchDemoReadiness(),
          ]);

        if (disposed) {
          return;
        }

        setTools(toolCatalog.tools);
        setSession(currentSession);
        setRuntimeStatus(currentRuntime);
        setReadyStatus(currentReady);
        setEvaluationDashboard(currentEvaluations);
        setProgressSnapshot(currentProgress);
        setDemoReadiness(currentDemoReadiness);
      } catch (err) {
        if (!disposed) {
          setError(err instanceof Error ? err.message : "Failed to bootstrap agent UI");
        }
      } finally {
        if (!disposed) {
          setBootLoading(false);
        }
      }
    }

    void bootstrap();

    return () => {
      disposed = true;
      clearPollingTimer();
      closeProgressStream();
    };
  }, []);

  const syncSession = async () => {
    const latestSession = await fetchSession(DEFAULT_SESSION_ID);
    setSession(latestSession);
  };

  const applyCompletedTaskResult = async (taskId: string, mode: "inline" | "celery") => {
    const taskStatus = await fetchTaskStatus(taskId);
    const now = new Date().toLocaleTimeString();

    if (taskStatus.status === "completed" && isChatResponse(taskStatus.result)) {
      setResult(taskStatus.result);
      setSession(taskStatus.result.session);
      setEvaluationDashboard(await fetchEvaluations());
      setDemoReadiness(await fetchDemoReadiness());
      await syncProgress(taskStatus.result.session.session_id);
      setQueueState({
        taskId,
        mode,
        status: "completed",
        lastUpdate: now,
      });
      return true;
    }

    if (taskStatus.status === "failed" || taskStatus.status === "missing") {
      setQueueState({
        taskId,
        mode,
        status: taskStatus.status,
        lastUpdate: now,
      });
      await syncProgress(DEFAULT_SESSION_ID);
      setError(
        taskStatus.status === "missing"
          ? "Async task was not found. Submit a new request or check the active queue backend."
          : "Async task failed. Check backend worker logs for details."
      );
      return true;
    }

    return false;
  };

  const pollTask = async (taskId: string) => {
    try {
      if (await applyCompletedTaskResult(taskId, "celery")) {
        clearPollingTimer();
        closeProgressStream();
        return;
      }

      const taskStatus = await fetchTaskStatus(taskId);
      const now = new Date().toLocaleTimeString();

      if (taskStatus.status === "failed" || taskStatus.status === "missing") {
        setQueueState({
          taskId,
          mode: "celery",
          status: taskStatus.status,
          lastUpdate: now,
        });
        await syncProgress(DEFAULT_SESSION_ID);
        setError(
          taskStatus.status === "missing"
            ? "Async task was not found. Submit a new request or check the active queue backend."
            : "Async task failed. Check backend worker logs for details."
        );
        clearPollingTimer();
        closeProgressStream();
        return;
      }

      const nextStatus = taskStatus.status === "running" ? "running" : "queued";
      setQueueState({
        taskId,
        mode: "celery",
        status: nextStatus,
        lastUpdate: now,
      });
      await syncProgress(DEFAULT_SESSION_ID);
      pollingTimerRef.current = window.setTimeout(() => {
        void pollTask(taskId);
      }, POLL_INTERVAL_MS);
    } catch (err) {
      setQueueState((current) => ({
        ...current,
        status: "failed",
        lastUpdate: new Date().toLocaleTimeString(),
      }));
      setError(err instanceof Error ? err.message : "Failed to poll async task status");
      clearPollingTimer();
      closeProgressStream();
    }
  };

  const submit = async () => {
    setLoading(true);
    setError(null);
    clearPollingTimer();
    closeProgressStream();
    setQueueState({
      taskId: null,
      mode: "idle",
      status: "idle",
      lastUpdate: null,
    });
    setResult(null);

    try {
      const task = await submitChatMessageAsync(message, DEFAULT_SESSION_ID);
      const now = new Date().toLocaleTimeString();

      setQueueState({
        taskId: task.task_id,
        mode: task.mode === "celery" ? "celery" : "inline",
        status: task.status === "completed" ? "completed" : "queued",
        lastUpdate: now,
      });
      openProgressStream(DEFAULT_SESSION_ID);
      await syncProgress(DEFAULT_SESSION_ID);

      if (task.mode === "inline") {
        const resolved = await applyCompletedTaskResult(task.task_id, "inline");
        if (!resolved) {
          await syncSession();
        }
      } else {
        setResult(null);
        pollingTimerRef.current = window.setTimeout(() => {
          void pollTask(task.task_id);
        }, POLL_INTERVAL_MS);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unknown request error");
      setQueueState({
        taskId: null,
        mode: "idle",
        status: "failed",
        lastUpdate: new Date().toLocaleTimeString(),
      });
      await syncProgress(DEFAULT_SESSION_ID);
      closeProgressStream();
    } finally {
      setLoading(false);
    }
  };

  const refreshEvaluations = async () => {
    setEvaluationDashboard(await fetchEvaluations());
    setDemoReadiness(await fetchDemoReadiness());
  };

  return {
    message,
    setMessage,
    result,
    session,
    tools,
    runtimeStatus,
    readyStatus,
    evaluationDashboard,
    demoReadiness,
    progressSnapshot,
    loading,
    bootLoading,
    error,
    queueState,
    submit,
    refreshEvaluations,
  };
}
