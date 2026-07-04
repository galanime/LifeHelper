import type { ChangeEvent } from "react";

import { Button, Card, Input, Progress, Space, Tag, Typography } from "antd";

import type { QueueState } from "../lib/types";

const { TextArea } = Input;
const { Paragraph, Text, Title } = Typography;

type ChatPanelProps = {
  message: string;
  loading: boolean;
  queueState: QueueState;
  onMessageChange: (value: string) => void;
  onSubmit: () => void;
};

export function ChatPanel(props: ChatPanelProps) {
  const { message, loading, queueState, onMessageChange, onSubmit } = props;
  const progressPercent =
    queueState.status === "completed"
      ? 100
      : queueState.status === "running"
        ? 68
        : queueState.status === "queued"
          ? 24
          : queueState.status === "failed" || queueState.status === "missing"
            ? 100
            : 0;
  const queueColor =
    queueState.status === "completed"
      ? "success"
      : queueState.status === "failed" || queueState.status === "missing"
        ? "error"
        : "processing";

  return (
    <Card className="surface-card" variant="borderless">
      <Space direction="vertical" size={14} className="full-width">
        <Text className="panel-kicker">Input</Text>
        <Title level={3} className="panel-title">
          Chat Request
        </Title>
        <Paragraph className="panel-copy">
          Ask for planning, search, or structured note generation and inspect how the
          agent breaks work into tool steps.
        </Paragraph>
        <Card className="queue-card" variant="borderless">
          <Space direction="vertical" size={10} className="full-width">
            <div className="list-item-heading">
              <Text strong>Queue status</Text>
              <Tag color={queueColor}>{queueState.status}</Tag>
            </div>
            <Progress
              percent={progressPercent}
              size="small"
              status={queueState.status === "failed" || queueState.status === "missing" ? "exception" : "active"}
              showInfo={false}
            />
            <Space wrap size={[8, 8]}>
              <Tag>Mode: {queueState.mode}</Tag>
              <Tag>Task: {queueState.taskId ?? "not submitted"}</Tag>
              <Tag>Updated: {queueState.lastUpdate ?? "waiting"}</Tag>
            </Space>
          </Space>
        </Card>
        <TextArea
          value={message}
          onChange={(e: ChangeEvent<HTMLTextAreaElement>) => onMessageChange(e.target.value)}
          rows={7}
          placeholder="Describe the task you want the agent to solve..."
        />
        <Button type="primary" size="large" onClick={onSubmit} loading={loading}>
          Queue Request
        </Button>
      </Space>
    </Card>
  );
}
