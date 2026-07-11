import { Card, Empty, List, Progress, Space, Statistic, Tag, Typography } from "antd";

import type { AppCopy } from "../lib/i18n";
import type { EvaluationDashboard } from "../lib/types";

const { Text, Title } = Typography;

function formatTimestamp(value: string) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

type EvaluationPanelProps = {
  copy: AppCopy["evaluation"];
  dashboard: EvaluationDashboard | null;
};

export function EvaluationPanel({ copy, dashboard }: EvaluationPanelProps) {
  if (!dashboard || dashboard.runs === 0) {
    return (
      <Card className="surface-card" variant="borderless">
        <Space direction="vertical" size={12} className="full-width">
          <div>
            <Text className="panel-kicker">{copy.kicker}</Text>
            <Title level={3} className="panel-title">
              {copy.title}
            </Title>
          </div>
          <Empty
            image={Empty.PRESENTED_IMAGE_SIMPLE}
            description={copy.empty}
          />
        </Space>
      </Card>
    );
  }

  const failureRate =
    dashboard.tool_successes + dashboard.tool_failures === 0
      ? 0
      : Math.round(
          (dashboard.tool_failures / (dashboard.tool_successes + dashboard.tool_failures)) * 100,
        );

  return (
    <Card className="surface-card" variant="borderless">
      <Space direction="vertical" size={18} className="full-width">
        <div>
          <Text className="panel-kicker">{copy.kicker}</Text>
          <Title level={3} className="panel-title">
            {copy.title}
          </Title>
        </div>

        <div className="evaluation-hero">
          <Progress
            type="dashboard"
            percent={Math.round(dashboard.average_task_completion_rate * 100)}
            strokeColor="#4f8fff"
          />
          <div className="stat-grid">
            <Statistic title={copy.recordedRuns} value={dashboard.runs} />
            <Statistic title={copy.completedTasks} value={dashboard.completed_tasks} />
            <Statistic title={copy.totalTasks} value={dashboard.total_tasks} />
            <Statistic title={copy.toolFailureRate} value={failureRate} suffix="%" />
            <Statistic
              title={copy.avgResponse}
              value={dashboard.average_response_time_ms}
              precision={0}
              suffix="ms"
            />
            <Statistic
              title={copy.toolSelection}
              value={dashboard.average_tool_selection_accuracy * 100}
              precision={0}
              suffix="%"
            />
            <Statistic title={copy.retryRate} value={dashboard.retry_rate * 100} precision={0} suffix="%" />
            <Statistic
              title={copy.humanRatings}
              value={dashboard.human_ratings}
            />
            <Statistic
              title={copy.avgHumanScore}
              value={dashboard.average_human_score ?? 0}
              precision={1}
            />
          </div>
        </div>

        <div className="evaluation-history">
          <Text strong>{copy.recentRuns}</Text>
          <List
            dataSource={[...dashboard.recent].reverse()}
            renderItem={(record, index) => (
              <List.Item className="list-item-card">
                <div className="list-item-heading full-width">
                  <div>
                    <Text>{copy.run} {dashboard.runs - index}</Text>
                    <br />
                    <Text type="secondary">
                      {record.session_id} - {formatTimestamp(record.timestamp)}
                    </Text>
                  </div>
                  <Space wrap>
                    <Tag color="blue">
                      {Math.round(record.summary.task_completion_rate * 100)}% {copy.complete}
                    </Tag>
                    <Tag color={record.summary.tool_failures ? "error" : "success"}>
                      {record.summary.tool_failures} {copy.failures}
                    </Tag>
                    <Tag color="geekblue">
                      {Math.round(record.summary.tool_selection_accuracy * 100)}% {copy.toolFit}
                    </Tag>
                    <Tag>{record.summary.trace_steps} {copy.traceSteps}</Tag>
                    <Tag>{record.summary.retry_count} {copy.retries}</Tag>
                    <Tag>{Math.round(record.summary.response_time_ms)}ms</Tag>
                    <Tag>{record.human_score ? `${record.human_score}/5` : copy.unrated}</Tag>
                  </Space>
                </div>
              </List.Item>
            )}
          />
        </div>
      </Space>
    </Card>
  );
}
