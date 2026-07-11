import { useMemo, useState } from "react";

import { FullscreenExitOutlined, FullscreenOutlined } from "@ant-design/icons";
import { Progress, Tag, Typography } from "antd";

import type { ProgressSnapshot, TaskNode, TraceStep } from "../lib/types";

const { Text, Title } = Typography;

type ExecutionGraphPanelProps = {
  locale: "en" | "zh";
  tasks: TaskNode[];
  trace: TraceStep[];
  progressSnapshot?: ProgressSnapshot | null;
  selectedTaskId: string | null;
  onSelectTask: (taskId: string, trigger: HTMLButtonElement) => void;
  focusMode: boolean;
  onToggleFocus: () => void;
};

const COPY = {
  zh: {
    kicker: "Execution graph",
    title: "执行图谱",
    emptyTitle: "等待第一次运行信号",
    emptyBody: "选择左侧场景或输入请求。Agent 运行后，任务节点会在这里按依赖关系点亮。",
    progress: "任务完成度",
    root: "根节点",
    depends: "依赖",
    events: "Event rail",
    waiting: "尚无事件",
    live: "实时",
    topology: "拓扑",
    timeline: "事件",
    focus: "专注",
    exitFocus: "退出专注",
  },
  en: {
    kicker: "Execution graph",
    title: "Run topology",
    emptyTitle: "Waiting for the first signal",
    emptyBody: "Choose a scenario or enter a request. Task nodes will light up here as the agent runs.",
    progress: "Task completion",
    root: "Root node",
    depends: "Depends on",
    events: "Event rail",
    waiting: "No events yet",
    live: "Live",
    topology: "Topology",
    timeline: "Events",
    focus: "Focus",
    exitFocus: "Exit focus",
  },
} as const;

const BLUEPRINT = [
  { id: "intent", zh: "识别意图", en: "Intent", tool: "classifier" },
  { id: "graph", zh: "生成图谱", en: "Task graph", tool: "planner" },
  { id: "tools", zh: "调用工具", en: "Tool calls", tool: "runtime" },
  { id: "answer", zh: "合成答案", en: "Synthesis", tool: "composer" },
];

const STATUS_LABELS = {
  zh: { done: "完成", partial: "部分完成", error: "失败", failed: "失败", running: "运行中", pending: "等待" },
  en: { done: "Done", partial: "Partial", error: "Failed", failed: "Failed", running: "Running", pending: "Pending" },
} as const;

function statusColor(status: string) {
  if (status === "done") return "success";
  if (status === "partial") return "warning";
  if (status === "error" || status === "failed") return "error";
  return "processing";
}

export function ExecutionGraphPanel({
  locale,
  tasks,
  trace,
  progressSnapshot,
  selectedTaskId,
  onSelectTask,
  focusMode,
  onToggleFocus,
}: ExecutionGraphPanelProps) {
  const [viewMode, setViewMode] = useState<"topology" | "timeline">("topology");
  const copy = COPY[locale];
  const completedTasks = tasks.filter((task) => task.status === "done").length;
  const progress = tasks.length ? Math.round((completedTasks / tasks.length) * 100) : 0;
  const recentTrace = trace.slice(-8);
  const visibleTrace = viewMode === "timeline" ? trace : recentTrace;
  const evidencePathIds = useMemo(() => {
    const path = new Set<string>();
    if (!selectedTaskId) return path;
    const byId = new Map(tasks.map((task) => [task.id, task]));
    const visitUpstream = (taskId: string) => {
      if (path.has(taskId)) return;
      path.add(taskId);
      byId.get(taskId)?.depends_on.forEach(visitUpstream);
    };
    visitUpstream(selectedTaskId);
    const visitDownstream = (taskId: string) => {
      tasks
        .filter((task) => task.depends_on.includes(taskId))
        .forEach((task) => {
          if (path.has(task.id)) return;
          path.add(task.id);
          visitDownstream(task.id);
        });
    };
    visitDownstream(selectedTaskId);
    return path;
  }, [selectedTaskId, tasks]);

  const selectTraceTask = (step: TraceStep, trigger: HTMLButtonElement) => {
    const matchingTask = step.task_id
      ? tasks.find((task) => task.id === step.task_id)
      : tasks.find((task) => task.tool === step.tool);
    if (matchingTask) {
      onSelectTask(matchingTask.id, trigger);
    }
  };

  return (
    <section className="execution-graph-panel" aria-label={copy.title}>
      <div className="instrument-heading graph-heading">
        <div>
          <Text className="instrument-kicker">{copy.kicker}</Text>
          <Title level={3}>{copy.title}</Title>
        </div>
        <div className="graph-heading-tools">
          <div className="graph-view-switch" role="group" aria-label={copy.title}>
            <button type="button" aria-pressed={viewMode === "topology"} className={viewMode === "topology" ? "is-active" : ""} onClick={() => setViewMode("topology")}>{copy.topology}</button>
            <button type="button" aria-pressed={viewMode === "timeline"} className={viewMode === "timeline" ? "is-active" : ""} onClick={() => setViewMode("timeline")}>{copy.timeline}</button>
          </div>
          <button type="button" className={`graph-focus-toggle ${focusMode ? "is-active" : ""}`} onClick={onToggleFocus} aria-pressed={focusMode} title={focusMode ? copy.exitFocus : copy.focus}>
            {focusMode ? <FullscreenExitOutlined /> : <FullscreenOutlined />}
            <span>{focusMode ? copy.exitFocus : copy.focus}</span>
          </button>
          <div className="graph-progress">
            <span>{copy.progress}</span>
            <strong>{progress}%</strong>
            <Progress percent={progress} size="small" showInfo={false} />
          </div>
        </div>
      </div>

      {viewMode === "topology" ? <div className={`graph-canvas ${tasks.length ? "has-run" : "is-blueprint"} ${selectedTaskId ? "has-evidence-beam" : ""}`}>
        <div className="graph-axis" aria-hidden="true" />
        {tasks.length ? (
          <div className="graph-node-field">
            {tasks.map((task, index) => {
              const selected = selectedTaskId === task.id;
              return (
                <button
                  type="button"
                  className={`execution-node execution-node-${task.status} ${selected ? "is-selected" : ""} ${selectedTaskId && evidencePathIds.has(task.id) ? "is-related" : ""} ${selectedTaskId && !evidencePathIds.has(task.id) ? "is-dimmed" : ""}`}
                  key={task.id}
                  aria-pressed={selected}
                  onClick={(event) => onSelectTask(task.id, event.currentTarget)}
                >
                  <span className="node-signal">{String(index + 1).padStart(2, "0")}</span>
                  <span className="node-copy">
                    <strong>{task.title}</strong>
                    <code>{task.tool}</code>
                    <small>
                      {task.depends_on.length
                        ? `${copy.depends}: ${task.depends_on.join(", ")}`
                        : copy.root}
                    </small>
                  </span>
                  <Tag color={statusColor(task.status)}>
                    {STATUS_LABELS[locale][task.status as keyof (typeof STATUS_LABELS)[typeof locale]] ?? task.status}
                  </Tag>
                </button>
              );
            })}
          </div>
        ) : (
          <div className="blueprint-field">
            <div className="blueprint-copy">
              <Text className="instrument-kicker">Blueprint</Text>
              <Title level={4}>{copy.emptyTitle}</Title>
              <Text>{copy.emptyBody}</Text>
            </div>
            <div className="blueprint-nodes" aria-label={copy.emptyTitle}>
              {BLUEPRINT.map((node, index) => (
                <div className="blueprint-node" key={node.id}>
                  <span>{index + 1}</span>
                  <strong>{node[locale]}</strong>
                  <code>{node.tool}</code>
                </div>
              ))}
            </div>
          </div>
        )}
      </div> : null}

      <div className={`event-rail ${viewMode === "timeline" ? "is-expanded" : ""}`}>
        <div className="event-rail-heading">
          <span>{copy.events}</span>
          {progressSnapshot?.status === "running" ? <Tag color="processing">{copy.live}</Tag> : null}
        </div>
        <div className="event-track">
          {visibleTrace.length ? (
            visibleTrace.map((step, index) => (
              <button
                type="button"
                className={`event-tick event-tick-${step.status}`}
                key={`${step.started_at ?? "event"}-${index}`}
                onClick={(event) => selectTraceTask(step, event.currentTarget)}
                disabled={!tasks.some((task) => step.task_id ? task.id === step.task_id : task.tool === step.tool)}
                title={step.detail}
              >
                <span>{step.step}</span>
                <small>{Math.round(step.duration_ms ?? 0)}ms</small>
              </button>
            ))
          ) : (
            <div className="event-empty">{copy.waiting}</div>
          )}
        </div>
      </div>
    </section>
  );
}
