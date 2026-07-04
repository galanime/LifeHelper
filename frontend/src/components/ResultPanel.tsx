import { useState } from "react";
import { Button, Card, Empty, Input, Rate, Space, Statistic, Tag, Typography, message } from "antd";

import { submitHumanScore } from "../lib/api";
import type { ChatResponse, QueueState } from "../lib/types";

const { Paragraph, Text, Title } = Typography;

type ResultPanelProps = {
  result: ChatResponse | null;
  queueState: QueueState;
  onScoreSubmitted: () => Promise<void>;
};

export function ResultPanel({ result, queueState, onScoreSubmitted }: ResultPanelProps) {
  const [score, setScore] = useState<number | null>(null);
  const [note, setNote] = useState("");
  const [saving, setSaving] = useState(false);

  const handleScoreSubmit = async () => {
    if (!result || score === null) {
      message.warning("Pick a score first.");
      return;
    }

    setSaving(true);
    try {
      await submitHumanScore(result.session.session_id, score, note);
      await onScoreSubmitted();
      message.success("Feedback saved.");
    } catch (err) {
      message.error(err instanceof Error ? err.message : "Failed to save feedback");
    } finally {
      setSaving(false);
    }
  };

  if (!result) {
    return (
      <Card className="surface-card" variant="borderless">
        {queueState.status === "queued" || queueState.status === "running" ? (
          <Space direction="vertical" size={12} className="full-width">
            <Tag color="processing">
              {queueState.status === "running" ? "Worker running" : "Queued for execution"}
            </Tag>
            <Empty
              image={Empty.PRESENTED_IMAGE_SIMPLE}
              description="The async task is in progress. This panel will populate automatically when the result is ready."
            />
          </Space>
        ) : (
          <Empty
            image={Empty.PRESENTED_IMAGE_SIMPLE}
            description="Run the agent to populate the final answer, intent label, and session summary."
          />
        )}
      </Card>
    );
  }

  return (
    <Card className="surface-card" variant="borderless">
      <Space direction="vertical" size={18} className="full-width">
        <div>
          <Text className="panel-kicker">Output</Text>
          <Title level={3} className="panel-title">
            Response Summary
          </Title>
        </div>
        <Paragraph className="result-answer">{result.answer}</Paragraph>
        <div className="stat-grid">
          <Statistic title="Intent" value={result.intent} />
          <Statistic title="Tools used" value={result.tools_used.length} />
          <Statistic title="Messages in session" value={result.session.messages.length} />
        </div>
        <div className="evaluation-snapshot">
          <Text className="panel-kicker">Evaluation</Text>
          <div className="stat-grid">
            <Statistic
              title="Task completion"
              value={result.evaluation.task_completion_rate * 100}
              precision={0}
              suffix="%"
            />
            <Statistic title="Tool successes" value={result.evaluation.tool_successes} />
            <Statistic title="Tool failures" value={result.evaluation.tool_failures} />
            <Statistic
              title="Tool fit"
              value={result.evaluation.tool_selection_accuracy * 100}
              precision={0}
              suffix="%"
            />
            <Statistic title="Trace steps" value={result.evaluation.trace_steps} />
            <Statistic title="Retries" value={result.evaluation.retry_count} />
            <Statistic
              title="Response time"
              value={result.evaluation.response_time_ms}
              precision={0}
              suffix="ms"
            />
          </div>
          <div className="human-score-box">
            <Text strong>Human rating</Text>
            <Rate value={score ?? undefined} onChange={setScore} />
            <Input.TextArea
              value={note}
              onChange={(event) => setNote(event.target.value)}
              placeholder="Optional feedback note"
              autoSize={{ minRows: 2, maxRows: 4 }}
            />
            <Button type="primary" onClick={handleScoreSubmit} loading={saving}>
              Save Rating
            </Button>
          </div>
        </div>
        {result.errors?.length ? (
          <Space wrap>
            {result.errors.map((entry) => (
              <Tag color="error" key={entry}>
                {entry}
              </Tag>
            ))}
          </Space>
        ) : null}
      </Space>
    </Card>
  );
}
