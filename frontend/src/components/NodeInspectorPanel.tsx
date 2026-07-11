import { useState } from "react";

import { CloseOutlined } from "@ant-design/icons";
import { Button, Progress, Tag, Typography } from "antd";

import type { ChatResponse, QueueState, TaskNode, TraceStep } from "../lib/types";

const { Paragraph, Text, Title } = Typography;

type NodeInspectorPanelProps = {
  locale: "en" | "zh";
  selectedTask: TaskNode | null;
  trace: TraceStep[];
  result: ChatResponse | null;
  queueState: QueueState;
  onOpenAudit: () => void;
  onClose: () => void;
};

const COPY = {
  zh: {
    kicker: "Node inspector",
    title: "节点检查器",
    empty: "选择执行图中的节点，查看它的依赖、工具、耗时和证据。",
    selected: "已选节点",
    tool: "工具",
    depends: "依赖",
    root: "无，根任务",
    evidence: "关联证据",
    inferred: "旧记录：按工具推断",
    noEvidence: "等待该节点产生 Trace。",
    output: "最终输出",
    waitingOutput: "运行完成后，这里会出现答案摘要和可靠性指标。",
    completion: "完成度",
    latency: "耗时",
    retries: "重试",
    audit: "打开完整回放",
    evidenceTab: "证据",
    contextTab: "上下文",
    outputTab: "结果",
    close: "收起证据面板",
  },
  en: {
    kicker: "Node inspector",
    title: "Node inspector",
    empty: "Select a node in the execution graph to inspect dependencies, tools, timing, and evidence.",
    selected: "Selected node",
    tool: "Tool",
    depends: "Dependencies",
    root: "None, root task",
    evidence: "Linked evidence",
    inferred: "Legacy record: inferred by tool",
    noEvidence: "Waiting for trace evidence from this node.",
    output: "Final output",
    waitingOutput: "The answer summary and reliability metrics will appear here after a run.",
    completion: "Completion",
    latency: "Latency",
    retries: "Retries",
    audit: "Open full replay",
    evidenceTab: "Evidence",
    contextTab: "Context",
    outputTab: "Result",
    close: "Close evidence panel",
  },
} as const;

const STATUS_LABELS = {
  zh: {
    idle: "空闲",
    queued: "排队中",
    running: "运行中",
    completed: "已完成",
    failed: "失败",
    missing: "缺失",
    done: "完成",
    partial: "部分完成",
    error: "失败",
    pending: "等待",
  },
  en: {
    idle: "Idle",
    queued: "Queued",
    running: "Running",
    completed: "Completed",
    failed: "Failed",
    missing: "Missing",
    done: "Done",
    partial: "Partial",
    error: "Failed",
    pending: "Pending",
  },
} as const;

function statusColor(status: string) {
  if (status === "completed" || status === "done") return "success";
  if (status === "partial") return "warning";
  if (status === "failed" || status === "missing" || status === "error") return "error";
  return status === "idle" ? "default" : "processing";
}

export function NodeInspectorPanel({
  locale,
  selectedTask,
  trace,
  result,
  queueState,
  onOpenAudit,
  onClose,
}: NodeInspectorPanelProps) {
  const [activeView, setActiveView] = useState<"evidence" | "context" | "output">("evidence");
  const copy = COPY[locale];
  const linkedTrace = selectedTask
    ? trace.filter((step) => step.task_id === selectedTask.id || (!step.task_id && step.tool === selectedTask.tool))
    : [];
  const usesLegacyFallback = linkedTrace.some((step) => !step.task_id);
  const completion = result ? Math.round(result.evaluation.task_completion_rate * 100) : 0;
  const statusLabels = STATUS_LABELS[locale] as Record<string, string>;

  return (
    <section className="node-inspector-panel" aria-label={copy.title}>
      <div className="instrument-heading inspector-heading">
        <div>
          <Text className="instrument-kicker">{copy.kicker}</Text>
          <Title level={3}>{copy.title}</Title>
        </div>
        <div className="inspector-heading-actions">
          <Tag color={statusColor(queueState.status)}>{statusLabels[queueState.status] ?? queueState.status}</Tag>
          <Button autoFocus type="text" icon={<CloseOutlined />} onClick={onClose} aria-label={copy.close} title={copy.close} />
        </div>
      </div>

      <div className="inspector-view-switch" role="group" aria-label={copy.title}>
        {([
          ["evidence", copy.evidenceTab],
          ["context", copy.contextTab],
          ["output", copy.outputTab],
        ] as const).map(([id, label]) => (
          <button type="button" aria-pressed={activeView === id} className={activeView === id ? "is-active" : ""} key={id} onClick={() => setActiveView(id)}>{label}</button>
        ))}
      </div>

      {activeView === "context" && selectedTask ? (
        <div className="inspector-node-card">
          <Text className="instrument-kicker">{copy.selected}</Text>
          <Title level={4}>{selectedTask.title}</Title>
          <div className="inspector-definition-list">
            <div>
              <span>{copy.tool}</span>
              <code>{selectedTask.tool}</code>
            </div>
            <div>
              <span>{copy.depends}</span>
              <strong>{selectedTask.depends_on.length ? selectedTask.depends_on.join(", ") : copy.root}</strong>
            </div>
          </div>
          <Tag color={statusColor(selectedTask.status)}>{statusLabels[selectedTask.status] ?? selectedTask.status}</Tag>
        </div>
      ) : activeView === "context" ? (
        <div className="inspector-empty">
          <span className="inspector-crosshair" aria-hidden="true" />
          <Text>{copy.empty}</Text>
        </div>
      ) : null}

      {activeView === "evidence" ? <div className="inspector-section evidence-section">
        <div className="evidence-heading-row">
          <Text className="instrument-kicker">{copy.evidence}</Text>
          {usesLegacyFallback && selectedTask ? <Tag>{copy.inferred}</Tag> : null}
        </div>
        {linkedTrace.length ? (
          <div className="evidence-stack">
            {linkedTrace.map((step, index) => (
              <div className="evidence-record" key={`${step.started_at ?? "trace"}-${index}`}>
                <div>
                  <strong>{step.step}</strong>
                  <small>{Math.round(step.duration_ms ?? 0)}ms</small>
                </div>
                <p>{step.detail}</p>
              </div>
            ))}
          </div>
        ) : (
          <Text className="inspector-muted">{copy.noEvidence}</Text>
        )}
      </div> : null}

      {activeView === "output" ? <div className="inspector-section output-section">
        <Text className="instrument-kicker">{copy.output}</Text>
        {result ? (
          <>
            <Paragraph className="inspector-answer">{result.answer}</Paragraph>
            <div className="inspector-metrics">
              <div>
                <span>{copy.completion}</span>
                <strong>{completion}%</strong>
              </div>
              <div>
                <span>{copy.latency}</span>
                <strong>{Math.round(result.evaluation.response_time_ms)}ms</strong>
              </div>
              <div>
                <span>{copy.retries}</span>
                <strong>{result.evaluation.retry_count}</strong>
              </div>
            </div>
            <Progress percent={completion} size="small" showInfo={false} />
          </>
        ) : (
          <Text className="inspector-muted">{copy.waitingOutput}</Text>
        )}
      </div> : null}

      <Button className="inspector-audit-button" onClick={onOpenAudit}>
        {copy.audit}
      </Button>
    </section>
  );
}
