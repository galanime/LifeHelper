import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Alert,
  App as AntApp,
  Button,
  ConfigProvider,
  Progress,
  Segmented,
  Space,
  Spin,
  Tag,
  Typography,
} from "antd";
import {
  AuditOutlined,
  BranchesOutlined,
  CodeOutlined,
  DashboardOutlined,
  ExperimentOutlined,
  LineChartOutlined,
  MenuFoldOutlined,
  MenuUnfoldOutlined,
  RobotOutlined,
  SettingOutlined,
  ToolOutlined,
} from "@ant-design/icons";

import { ChatPanel } from "./components/ChatPanel";
import { CommandPalette } from "./components/CommandPalette";
import { ExecutionGraphPanel } from "./components/ExecutionGraphPanel";
import { NodeInspectorPanel } from "./components/NodeInspectorPanel";
import { useAgent } from "./hooks/useAgent";
import { appCopy, localeOptions, type Locale } from "./lib/i18n";
import type { TaskNode, TraceStep } from "./lib/types";
import type { WorkspaceId } from "./lib/uiTypes";

const { Text, Title } = Typography;

const DemoReadinessPanel = lazy(() =>
  import("./components/DemoReadinessPanel").then(({ DemoReadinessPanel }) => ({ default: DemoReadinessPanel })),
);
const EvaluationPanel = lazy(() =>
  import("./components/EvaluationPanel").then(({ EvaluationPanel }) => ({ default: EvaluationPanel })),
);
const ResultPanel = lazy(() =>
  import("./components/ResultPanel").then(({ ResultPanel }) => ({ default: ResultPanel })),
);
const SessionHistoryPanel = lazy(() =>
  import("./components/SessionHistoryPanel").then(({ SessionHistoryPanel }) => ({ default: SessionHistoryPanel })),
);
const ToolCatalogPanel = lazy(() =>
  import("./components/ToolCatalogPanel").then(({ ToolCatalogPanel }) => ({ default: ToolCatalogPanel })),
);
const ToolPanel = lazy(() =>
  import("./components/ToolPanel").then(({ ToolPanel }) => ({ default: ToolPanel })),
);
const TracePanel = lazy(() =>
  import("./components/TracePanel").then(({ TracePanel }) => ({ default: TracePanel })),
);

const EMPTY_TASKS: TaskNode[] = [];
const EMPTY_TRACE: TraceStep[] = [];

const UI_COPY = {
  zh: {
    product: "Agent 飞行记录仪",
    session: "演示会话",
    command: "命令中心",
    newRun: "返回运行实验室",
    run: "运行",
    running: "运行中",
    ready: "就绪",
    scenarioKicker: "Scenario library",
    scenarioTitle: "装载一个演示场景",
    scenarioHint: "选择场景只会填入 Composer，由你确认后运行。",
    overview: ["总览", "运行、会话与就绪度摘要"],
    runLab: ["运行实验室", "Composer、执行图和节点证据"],
    sessions: ["当前会话回放", "Trace、DAG 与调试报告"],
    tools: ["工具沙箱", "独立验证工具输入与输出"],
    evaluations: ["评估", "完成率、延迟与人工评分"],
    runtime: ["运行环境", "Mock/Live、队列和存储状态"],
    stages: ["Intent", "Task graph", "Tool calls", "Synthesis"],
    metrics: {
      completion: "任务完成",
      toolFit: "工具匹配",
      trace: "Trace",
      latency: "响应耗时",
    },
    noResult: "完成一次运行后，总览会显示输出和评估摘要。",
    safeRuntime: "公开演示只展示 readiness 和模式，不展示凭据值。",
  },
  en: {
    product: "Agent flight recorder",
    session: "Demo session",
    command: "Command center",
    newRun: "Back to run lab",
    run: "Run",
    running: "Running",
    ready: "Ready",
    scenarioKicker: "Scenario library",
    scenarioTitle: "Load a demo scenario",
    scenarioHint: "Choosing a scenario only loads the composer. You decide when to run it.",
    overview: ["Overview", "Runs, sessions, and readiness"],
    runLab: ["Run lab", "Composer, execution graph, and node evidence"],
    sessions: ["Current-session replay", "Trace, DAG, and debug reports"],
    tools: ["Tool sandbox", "Validate tool inputs and outputs"],
    evaluations: ["Evaluations", "Completion, latency, and human ratings"],
    runtime: ["Runtime", "Mock/live, queue, and storage status"],
    stages: ["Intent", "Task graph", "Tool calls", "Synthesis"],
    metrics: {
      completion: "Completion",
      toolFit: "Tool fit",
      trace: "Trace",
      latency: "Latency",
    },
    noResult: "Run a scenario to populate the output and evaluation summary.",
    safeRuntime: "The public demo shows readiness and mode only, never credential values.",
  },
} as const;

function stageIndexFor(activeStep: string, hasResult: boolean) {
  if (hasResult) return 4;
  const normalized = activeStep.toLowerCase();
  if (normalized.includes("final") || normalized.includes("answer")) return 3;
  if (normalized.includes("tool") || normalized.includes("task-")) return 2;
  if (normalized.includes("graph") || normalized.includes("plan")) return 1;
  return 0;
}

export function App() {
  const [locale, setLocale] = useState<Locale>("zh");
  const [activeWorkspace, setActiveWorkspace] = useState<WorkspaceId>("run");
  const [navigationCompact, setNavigationCompact] = useState(false);
  const [commandOpen, setCommandOpen] = useState(false);
  const [selectedTaskId, setSelectedTaskId] = useState<string | null>(null);
  const [inspectorOpen, setInspectorOpen] = useState(false);
  const [focusMode, setFocusMode] = useState(false);
  const inspectorTriggerRef = useRef<HTMLButtonElement | null>(null);
  const t = appCopy[locale];
  const ui = UI_COPY[locale];
  const taskStatusCopy = t.status.taskStatus as Record<string, string>;
  const queueModeCopy = t.status.queueMode as Record<string, string>;
  const {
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
  } = useAgent();

  const isRunning = queueState.status === "queued" || queueState.status === "running" || loading;
  const activeProgressSnapshot = queueState.status !== "idle" || result ? progressSnapshot : null;
  const activeTasks = (isRunning ? activeProgressSnapshot?.tasks : result?.tasks ?? activeProgressSnapshot?.tasks) ?? EMPTY_TASKS;
  const activeTrace = (isRunning ? activeProgressSnapshot?.trace_tail : result?.trace ?? activeProgressSnapshot?.trace_tail) ?? EMPTY_TRACE;
  const displayResult = isRunning ? null : result;
  const completionPercent = result ? Math.round(result.evaluation.task_completion_rate * 100) : 0;
  const toolFitPercent = result ? Math.round(result.evaluation.tool_selection_accuracy * 100) : readyStatus?.ready ? 100 : 0;
  const traceStepCount = result?.trace.length ?? activeProgressSnapshot?.trace_tail.length ?? 0;
  const activeStep = activeProgressSnapshot?.current_step ?? (result ? t.status.final : t.status.awaitingRequest);
  const runLatency = result ? `${Math.round(result.evaluation.response_time_ms)}ms` : "—";
  const stackReadyLabel = readyStatus?.ready ? t.status.stackReady : bootLoading ? t.status.bootingStack : t.status.needsConfig;
  const queueModeLabel = runtimeStatus?.queue_mode
    ? queueModeCopy[runtimeStatus.queue_mode] ?? runtimeStatus.queue_mode
    : t.status.loading;
  const providerLabel = runtimeStatus?.llm_provider ?? t.status.loading;
  const selectedTask = activeTasks.find((task) => task.id === selectedTaskId) ?? null;
  const stageIndex = !result && !isRunning ? -1 : stageIndexFor(activeStep, Boolean(result));
  const workspaceMeta = {
    overview: ui.overview,
    run: ui.runLab,
    sessions: ui.sessions,
    tools: ui.tools,
    evaluations: ui.evaluations,
    runtime: ui.runtime,
  }[activeWorkspace];

  useEffect(() => {
    if (selectedTaskId && !activeTasks.some((task) => task.id === selectedTaskId)) {
      setSelectedTaskId(null);
      setInspectorOpen(false);
    }
  }, [activeTasks, selectedTaskId]);

  const closeInspector = useCallback(() => {
    setInspectorOpen(false);
    window.requestAnimationFrame(() => inspectorTriggerRef.current?.focus());
  }, []);

  useEffect(() => {
    if (!inspectorOpen) return;
    const handleInspectorEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        closeInspector();
      }
    };
    window.addEventListener("keydown", handleInspectorEscape);
    return () => window.removeEventListener("keydown", handleInspectorEscape);
  }, [closeInspector, inspectorOpen]);

  const submitFromComposer = () => {
    setSelectedTaskId(null);
    setInspectorOpen(false);
    void submit();
  };

  const toggleGraphFocus = () => {
    if (!focusMode) setInspectorOpen(false);
    setFocusMode((current) => !current);
  };

  useEffect(() => {
    const handleShortcut = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setCommandOpen((current) => !current);
      }
    };
    window.addEventListener("keydown", handleShortcut);
    return () => window.removeEventListener("keydown", handleShortcut);
  }, []);

  const navigationItems = useMemo(
    () => [
      { id: "overview" as const, label: ui.overview[0], icon: <DashboardOutlined /> },
      { id: "run" as const, label: ui.runLab[0], icon: <ExperimentOutlined /> },
      { id: "sessions" as const, label: ui.sessions[0], icon: <BranchesOutlined /> },
      { id: "tools" as const, label: ui.tools[0], icon: <ToolOutlined /> },
      { id: "evaluations" as const, label: ui.evaluations[0], icon: <LineChartOutlined /> },
      { id: "runtime" as const, label: ui.runtime[0], icon: <SettingOutlined /> },
    ],
    [ui],
  );

  const renderWorkspace = () => {
    if (activeWorkspace === "run") {
      return (
        <div className={`run-lab-grid ${inspectorOpen ? "has-open-inspector" : ""}`}>
          <aside className="composer-dock instrument-panel">
            <ChatPanel
              copy={t.chat}
              queueStatusCopy={taskStatusCopy}
              queueModeCopy={queueModeCopy}
              message={message}
              loading={loading}
              queueState={queueState}
              onMessageChange={setMessage}
              onSubmit={submitFromComposer}
            />
            <div className="scenario-library">
              <Text className="instrument-kicker">{ui.scenarioKicker}</Text>
              <Title level={4}>{ui.scenarioTitle}</Title>
              <Text>{ui.scenarioHint}</Text>
              <div className="scenario-list">
                {t.hero.examples.map((example, index) => (
                  <button type="button" key={example} onClick={() => setMessage(example)}>
                    <span>{String(index + 1).padStart(2, "0")}</span>
                    <strong>{example}</strong>
                  </button>
                ))}
              </div>
            </div>
          </aside>
          <main className="graph-dock instrument-panel">
            <ExecutionGraphPanel
              locale={locale}
              tasks={activeTasks}
              trace={activeTrace}
              progressSnapshot={activeProgressSnapshot}
              selectedTaskId={selectedTask?.id ?? null}
              onSelectTask={(taskId, trigger) => {
                inspectorTriggerRef.current = trigger;
                setSelectedTaskId(taskId);
                setInspectorOpen(true);
              }}
              focusMode={focusMode}
              onToggleFocus={toggleGraphFocus}
            />
          </main>
          {inspectorOpen && selectedTask ? <aside className="inspector-dock instrument-panel" role="dialog" aria-modal="false" aria-label={locale === "zh" ? "节点证据" : "Node evidence"}>
            <NodeInspectorPanel
              locale={locale}
              selectedTask={selectedTask}
              trace={activeTrace}
              result={displayResult}
              queueState={queueState}
              onOpenAudit={() => setActiveWorkspace("sessions")}
              onClose={closeInspector}
            />
          </aside> : null}
        </div>
      );
    }

    if (activeWorkspace === "sessions") {
      return (
        <div className="workspace-scroll single-workspace">
          <TracePanel
            copy={t.trace}
            trace={result?.trace ?? []}
            tasks={result?.tasks ?? []}
            sessionId={session?.session_id ?? "demo-session"}
          />
        </div>
      );
    }

    if (activeWorkspace === "tools") {
      return (
        <div className="workspace-scroll split-workspace">
          <ToolCatalogPanel copy={t.toolCatalog} tools={tools} />
          <ToolPanel
            copy={t.toolPanel}
            toolsUsed={result?.tools_used ?? []}
            lastIntent={result?.intent ?? session?.last_intent}
            completedSteps={result?.tasks.filter((task) => task.status === "done").map((task) => task.id) ?? []}
            runtimeStatus={runtimeStatus}
            readyStatus={readyStatus}
            progressSnapshot={activeProgressSnapshot}
          />
        </div>
      );
    }

    if (activeWorkspace === "evaluations") {
      return (
        <div className="workspace-scroll evaluation-workspace">
          <EvaluationPanel copy={t.evaluation} dashboard={evaluationDashboard} />
          <DemoReadinessPanel copy={t.readiness} readiness={demoReadiness} />
        </div>
      );
    }

    if (activeWorkspace === "runtime") {
      return (
        <div className="workspace-scroll runtime-workspace">
          <section className="runtime-safe-card">
            <Text className="instrument-kicker">Public-safe runtime</Text>
            <Title level={3}>{ui.runtime[0]}</Title>
            <Text>{ui.safeRuntime}</Text>
            <div className="runtime-status-matrix">
              <div><span>Stack</span><strong>{stackReadyLabel}</strong></div>
              <div><span>Queue</span><strong>{queueModeLabel}</strong></div>
              <div><span>Model</span><strong>{providerLabel}</strong></div>
              <div><span>Session</span><strong>{runtimeStatus?.session_backend ?? "—"}</strong></div>
              <div><span>Search</span><strong>{runtimeStatus?.search_provider ?? "—"}</strong></div>
              <div><span>Map</span><strong>{runtimeStatus?.map_provider ?? "—"}</strong></div>
            </div>
          </section>
          <DemoReadinessPanel copy={t.readiness} readiness={demoReadiness} />
        </div>
      );
    }

    return (
      <div className="workspace-scroll overview-workspace">
        <section className="overview-metric-band">
          <div><span>{ui.metrics.completion}</span><strong>{completionPercent}%</strong><Progress percent={completionPercent} showInfo={false} size="small" /></div>
          <div><span>{ui.metrics.toolFit}</span><strong>{toolFitPercent}%</strong><Progress percent={toolFitPercent} showInfo={false} size="small" /></div>
          <div><span>{ui.metrics.trace}</span><strong>{traceStepCount}</strong><small>events</small></div>
          <div><span>{ui.metrics.latency}</span><strong>{runLatency}</strong><small>{queueModeLabel}</small></div>
        </section>
        <div className="overview-grid">
          <ResultPanel
            copy={t.result}
            queueStatusCopy={taskStatusCopy}
            result={result}
            queueState={queueState}
            onScoreSubmitted={refreshEvaluations}
          />
          <SessionHistoryPanel copy={t.history} session={session} />
          <DemoReadinessPanel copy={t.readiness} readiness={demoReadiness} />
        </div>
      </div>
    );
  };

  return (
    <ConfigProvider
      theme={{
        token: {
          colorPrimary: "#087e77",
          colorInfo: "#087e77",
          colorSuccess: "#2c8f64",
          colorWarning: "#c57a20",
          colorError: "#b94735",
          colorBgBase: "#f2f5f1",
          colorTextBase: "#17201c",
          borderRadius: 12,
          fontFamily: `"Segoe UI Variable", "Microsoft YaHei UI", "PingFang SC", sans-serif`,
        },
      }}
    >
      <AntApp>
        <div className={`observatory-shell ${navigationCompact ? "navigation-compact" : ""} ${focusMode ? "is-focus-mode" : ""}`}>
          <aside className="observatory-rail">
            <div className="observatory-brand">
              <span className="brand-instrument"><RobotOutlined /></span>
              <div>
                <strong>LifeHelper</strong>
                <small>{ui.product}</small>
              </div>
            </div>
            <nav className="workspace-navigation" aria-label="Workspace navigation">
              {navigationItems.map((item) => (
                <button
                  type="button"
                  key={item.id}
                  className={activeWorkspace === item.id ? "is-active" : ""}
                  aria-current={activeWorkspace === item.id ? "page" : undefined}
                  onClick={() => {
                    setActiveWorkspace(item.id);
                    if (item.id !== "run") {
                      setInspectorOpen(false);
                      setSelectedTaskId(null);
                    }
                  }}
                  aria-label={item.label}
                  title={item.label}
                >
                  {item.icon}
                  <span className="nav-label">{item.label}</span>
                </button>
              ))}
            </nav>
            <div className="rail-session-card">
              <span className={`rail-pulse ${isRunning ? "is-running" : ""}`} />
              <div>
                <small>{ui.session}</small>
                <strong>{session?.session_id ?? "demo-session"}</strong>
              </div>
            </div>
            <button
              type="button"
              className="navigation-toggle"
              onClick={() => setNavigationCompact((current) => !current)}
              aria-label={navigationCompact ? "Expand navigation" : "Collapse navigation"}
            >
              {navigationCompact ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />}
            </button>
          </aside>

          <main className="observatory-main">
            <header className="workspace-header">
              <div>
                <Text className="instrument-kicker">LifeHelper / {activeWorkspace}</Text>
                <Title level={2}>{workspaceMeta[0]}</Title>
                <Text>{workspaceMeta[1]}</Text>
              </div>
              <div className="workspace-actions">
                <Segmented
                  className="language-switch"
                  value={locale}
                  options={localeOptions.map((option) => ({ label: option.label, value: option.value }))}
                  onChange={(value) => setLocale(value as Locale)}
                />
                <Button icon={<CodeOutlined />} onClick={() => setCommandOpen(true)}>
                  <span className="command-button-label">{ui.command}</span><kbd>Ctrl K</kbd>
                </Button>
                {activeWorkspace !== "run" ? <Button type="primary" onClick={() => setActiveWorkspace("run")}>{ui.newRun}</Button> : null}
              </div>
            </header>

            <div className={`run-signal-spine ${isRunning ? "is-running" : ""}`}>
              <div className="spine-meta">
                <span className="signal-beacon" />
                <strong>{isRunning ? ui.running : ui.ready}</strong>
                <code role="status" aria-live="polite">{activeStep}</code>
              </div>
              <ol>
                {ui.stages.map((stage, index) => (
                  <li className={index < stageIndex ? "is-done" : index === stageIndex ? "is-active" : ""} key={stage}>
                    <span>{index + 1}</span>
                    <strong>{stage}</strong>
                  </li>
                ))}
              </ol>
              <div className="spine-runtime">
                <Tag color={readyStatus?.ready ? "success" : "warning"}>{stackReadyLabel}</Tag>
                <Tag>{queueModeLabel}</Tag>
                <Tag>{providerLabel}</Tag>
              </div>
            </div>

            {bootLoading ? (
              <div className="workspace-loading"><Spin /><Text>{t.command.loadingStack}</Text></div>
            ) : null}
            {error ? <Alert className="workspace-alert" role="alert" type="error" showIcon message={t.command.requestError} description={error} /> : null}

            <div className="workspace-stage">
              <Suspense fallback={<div className="workspace-loading"><Spin /><Text>{t.command.loadingStack}</Text></div>}>
                {renderWorkspace()}
              </Suspense>
            </div>
          </main>
        </div>

        <CommandPalette
          locale={locale}
          open={commandOpen}
          scenarios={[...t.hero.examples]}
          onClose={() => setCommandOpen(false)}
          onNavigate={setActiveWorkspace}
          onSelectScenario={setMessage}
        />
      </AntApp>
    </ConfigProvider>
  );
}
