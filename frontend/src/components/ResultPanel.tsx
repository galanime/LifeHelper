import { useEffect, useState } from "react";
import { Button, Card, Empty, Input, Rate, Space, Statistic, Tag, Typography, message } from "antd";

import { submitHumanScore } from "../lib/api";
import type { AppCopy } from "../lib/i18n";
import type { ChatResponse, QueueState } from "../lib/types";

const { Paragraph, Text, Title } = Typography;

type ResultPanelProps = {
  copy: AppCopy["result"];
  queueStatusCopy: Record<string, string>;
  result: ChatResponse | null;
  queueState: QueueState;
  onScoreSubmitted: () => Promise<void>;
};

export function ResultPanel({ copy, queueStatusCopy, result, queueState, onScoreSubmitted }: ResultPanelProps) {
  const [score, setScore] = useState<number | null>(null);
  const [note, setNote] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setScore(null);
    setNote("");
  }, [result]);

  const handleScoreSubmit = async () => {
    if (!result || score === null) {
      message.warning(copy.pickScore);
      return;
    }

    setSaving(true);
    try {
      await submitHumanScore(result.session.session_id, score, note);
      await onScoreSubmitted();
      message.success(copy.feedbackSaved);
    } catch (err) {
      message.error(err instanceof Error ? err.message : copy.feedbackFailed);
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
              {queueState.status === "running" ? copy.running : copy.queued}
            </Tag>
            <Empty
              image={Empty.PRESENTED_IMAGE_SIMPLE}
              description={copy.inProgress}
            />
          </Space>
        ) : (
          <Empty
            image={Empty.PRESENTED_IMAGE_SIMPLE}
            description={copy.empty}
          />
        )}
      </Card>
    );
  }

  return (
    <Card className="surface-card" variant="borderless">
      <Space direction="vertical" size={18} className="full-width">
        <div>
          <Text className="panel-kicker">{copy.outputKicker}</Text>
          <Title level={3} className="panel-title">
            {copy.title}
          </Title>
        </div>
        <Paragraph className="result-answer">{result.answer}</Paragraph>
        <div className="stat-grid">
          <Statistic title={copy.intent} value={result.intent} />
          <Statistic title={copy.toolsUsed} value={result.tools_used.length} />
          <Statistic title={copy.messagesInSession} value={result.session.messages.length} />
        </div>
        <div className="evaluation-snapshot">
          <Text className="panel-kicker">{copy.evaluation}</Text>
          <div className="stat-grid">
            <Statistic
              title={copy.taskCompletion}
              value={result.evaluation.task_completion_rate * 100}
              precision={0}
              suffix="%"
            />
            <Statistic title={copy.toolSuccesses} value={result.evaluation.tool_successes} />
            <Statistic title={copy.toolFailures} value={result.evaluation.tool_failures} />
            <Statistic
              title={copy.toolFit}
              value={result.evaluation.tool_selection_accuracy * 100}
              precision={0}
              suffix="%"
            />
            <Statistic title={copy.traceSteps} value={result.evaluation.trace_steps} />
            <Statistic title={copy.retries} value={result.evaluation.retry_count} />
            <Statistic
              title={copy.responseTime}
              value={result.evaluation.response_time_ms}
              precision={0}
              suffix="ms"
            />
          </div>
          <div className="human-score-box">
            <Text strong>{copy.humanRating}</Text>
            <Rate value={score ?? undefined} onChange={setScore} />
            <Input.TextArea
              value={note}
              onChange={(event) => setNote(event.target.value)}
              placeholder={copy.notePlaceholder}
              autoSize={{ minRows: 2, maxRows: 4 }}
            />
            <Button type="primary" onClick={handleScoreSubmit} loading={saving}>
              {copy.saveRating}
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
