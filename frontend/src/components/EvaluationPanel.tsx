import { Card, Empty, List, Progress, Space, Statistic, Tag, Typography } from "antd";

import type { EvaluationDashboard } from "../lib/types";

const { Text, Title } = Typography;

function formatTimestamp(value: string) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

type EvaluationPanelProps = {
  dashboard: EvaluationDashboard | null;
};

export function EvaluationPanel({ dashboard }: EvaluationPanelProps) {
  if (!dashboard || dashboard.runs === 0) {
    return (
      <Card className="surface-card" variant="borderless">
        <Space direction="vertical" size={12} className="full-width">
          <div>
            <Text className="panel-kicker">Evaluation</Text>
            <Title level={3} className="panel-title">
              Offline Metrics Dashboard
            </Title>
          </div>
          <Empty
            image={Empty.PRESENTED_IMAGE_SIMPLE}
            description="Run the agent once to accumulate completion, tool, and trace metrics."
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
          <Text className="panel-kicker">Evaluation</Text>
          <Title level={3} className="panel-title">
            Offline Metrics Dashboard
          </Title>
        </div>

        <div className="evaluation-hero">
          <Progress
            type="dashboard"
            percent={Math.round(dashboard.average_task_completion_rate * 100)}
            strokeColor="#4f8fff"
          />
          <div className="stat-grid">
            <Statistic title="Recorded runs" value={dashboard.runs} />
            <Statistic title="Completed tasks" value={dashboard.completed_tasks} />
            <Statistic title="Total tasks" value={dashboard.total_tasks} />
            <Statistic title="Tool failure rate" value={failureRate} suffix="%" />
            <Statistic
              title="Avg response"
              value={dashboard.average_response_time_ms}
              precision={0}
              suffix="ms"
            />
            <Statistic
              title="Tool selection"
              value={dashboard.average_tool_selection_accuracy * 100}
              precision={0}
              suffix="%"
            />
            <Statistic title="Retry rate" value={dashboard.retry_rate * 100} precision={0} suffix="%" />
            <Statistic
              title="Human ratings"
              value={dashboard.human_ratings}
            />
            <Statistic
              title="Avg human score"
              value={dashboard.average_human_score ?? 0}
              precision={1}
            />
          </div>
        </div>

        <div className="evaluation-history">
          <Text strong>Recent runs</Text>
          <List
            dataSource={[...dashboard.recent].reverse()}
            renderItem={(record, index) => (
              <List.Item className="list-item-card">
                <div className="list-item-heading full-width">
                  <div>
                    <Text>Run {dashboard.runs - index}</Text>
                    <br />
                    <Text type="secondary">
                      {record.session_id} - {formatTimestamp(record.timestamp)}
                    </Text>
                  </div>
                  <Space wrap>
                    <Tag color="blue">
                      {Math.round(record.summary.task_completion_rate * 100)}% complete
                    </Tag>
                    <Tag color={record.summary.tool_failures ? "error" : "success"}>
                      {record.summary.tool_failures} failures
                    </Tag>
                    <Tag color="geekblue">
                      {Math.round(record.summary.tool_selection_accuracy * 100)}% tool fit
                    </Tag>
                    <Tag>{record.summary.trace_steps} trace steps</Tag>
                    <Tag>{record.summary.retry_count} retries</Tag>
                    <Tag>{Math.round(record.summary.response_time_ms)}ms</Tag>
                    <Tag>{record.human_score ? `${record.human_score}/5` : "unrated"}</Tag>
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
