import type { ChangeEvent } from "react";

import { Button, Card, Input, Progress, Tag, Typography } from "antd";

import type { AppCopy } from "../lib/i18n";
import type { QueueState } from "../lib/types";

const { TextArea } = Input;
const { Paragraph, Text, Title } = Typography;

type ChatPanelProps = {
  copy: AppCopy["chat"];
  queueStatusCopy: Record<string, string>;
  queueModeCopy: Record<string, string>;
  message: string;
  loading: boolean;
  queueState: QueueState;
  onMessageChange: (value: string) => void;
  onSubmit: () => void;
};

export function ChatPanel(props: ChatPanelProps) {
  const { copy, queueStatusCopy, queueModeCopy, message, loading, queueState, onMessageChange, onSubmit } = props;
  const canSubmit = Boolean(message.trim()) && !loading;
  const isActive = queueState.status === "queued" || queueState.status === "running";
  const progressPercent = queueState.status === "completed" || queueState.status === "failed" || queueState.status === "missing" ? 100 : 0;
  const queueColor =
    queueState.status === "completed"
      ? "success"
      : queueState.status === "failed" || queueState.status === "missing"
        ? "error"
        : "processing";

  return (
    <Card className="surface-card composer-card" variant="borderless">
      <div className="composer-heading">
        <div>
          <Text className="panel-kicker">{copy.kicker}</Text>
          <Title level={3} className="panel-title">{copy.title}</Title>
        </div>
        <Tag color={queueColor}>{queueStatusCopy[queueState.status] ?? queueState.status}</Tag>
      </div>
      <Paragraph className="panel-copy">{copy.copy}</Paragraph>
      <div className="composer-input-wrap">
        <TextArea
          value={message}
          onChange={(e: ChangeEvent<HTMLTextAreaElement>) => onMessageChange(e.target.value)}
          rows={4}
          placeholder={copy.placeholder}
        />
        <span className="composer-character-count">{message.length}</span>
      </div>
      <div className="composer-footer">
        <details className="queue-details">
          <summary>
            <span className={`queue-summary-dot queue-${queueState.status}`} aria-hidden="true" />
            <span>{copy.queueStatus}</span>
          </summary>
          <div className="queue-detail-content">
            {isActive ? (
              <div className="queue-activity-track" role="progressbar" aria-label={queueStatusCopy[queueState.status] ?? queueState.status}><span /></div>
            ) : (
              <Progress percent={progressPercent} size="small" status={queueState.status === "failed" || queueState.status === "missing" ? "exception" : "success"} showInfo={false} />
            )}
            <dl>
              <div><dt>{copy.mode}</dt><dd>{queueModeCopy[queueState.mode] ?? queueState.mode}</dd></div>
              <div><dt>{copy.task}</dt><dd>{queueState.taskId ?? copy.notSubmitted}</dd></div>
              <div><dt>{copy.updated}</dt><dd>{queueState.lastUpdate ?? copy.updateWaiting}</dd></div>
            </dl>
          </div>
        </details>
        <Button type="primary" size="large" onClick={onSubmit} loading={loading} disabled={!canSubmit}>{copy.submit}</Button>
      </div>
    </Card>
  );
}
