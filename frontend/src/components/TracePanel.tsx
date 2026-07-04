import { useState } from "react";
import { DownloadOutlined, PlayCircleOutlined } from "@ant-design/icons";
import {
  Alert,
  Button,
  Card,
  Col,
  List,
  Progress,
  Row,
  Space,
  Statistic,
  Tag,
  Timeline,
  Typography,
  message,
} from "antd";

import { fetchDebugReport, fetchSessionReplay } from "../lib/api";
import type { ReplayEvent, SessionReplay, TaskNode, TraceStep } from "../lib/types";

const { Text, Title } = Typography;

type TracePanelProps = {
  trace: TraceStep[];
  tasks: TaskNode[];
  sessionId: string;
};

function downloadMarkdown(filename: string, markdown: string) {
  const blob = new Blob([markdown], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
}

export function TracePanel({ trace, tasks, sessionId }: TracePanelProps) {
  const [downloadLoading, setDownloadLoading] = useState(false);
  const [replayLoading, setReplayLoading] = useState(false);
  const [replay, setReplay] = useState<SessionReplay | null>(null);
  const completedTasks = tasks.filter((task) => task.status === "done").length;
  const erroredSteps = trace.filter((step) => step.status === "error").length;
  const totalTraceDuration = trace.reduce((total, step) => total + (step.duration_ms ?? 0), 0);
  const progressPercent = tasks.length ? Math.round((completedTasks / tasks.length) * 100) : 0;
  const taskEdges = tasks.flatMap((task) =>
    task.depends_on.map((dependency) => ({
      from: dependency,
      to: task.id,
    }))
  );

  const handleDownloadReport = async () => {
    setDownloadLoading(true);
    try {
      const report = await fetchDebugReport(sessionId);
      downloadMarkdown(`lifehelper-debug-${sessionId}.md`, report.markdown);
    } catch (err) {
      message.error(err instanceof Error ? err.message : "Failed to download debug report");
    } finally {
      setDownloadLoading(false);
    }
  };

  const handleLoadReplay = async () => {
    setReplayLoading(true);
    try {
      const payload = await fetchSessionReplay(sessionId);
      setReplay(payload);
      if (!payload.available) {
        message.info("No completed replay is available for this session yet");
      }
    } catch (err) {
      message.error(err instanceof Error ? err.message : "Failed to load session replay");
    } finally {
      setReplayLoading(false);
    }
  };

  const replayItems = replay?.events.map((event: ReplayEvent) => ({
    color: event.status === "error" ? "red" : event.status === "partial" ? "orange" : "blue",
    children: (
      <div className="replay-event">
        <Space wrap>
          <Tag>{event.sequence}</Tag>
          <Text strong>{event.title}</Text>
          {event.tool ? <Tag color="geekblue">{event.tool}</Tag> : null}
          <Tag>{Math.round(event.duration_ms ?? 0)}ms</Tag>
          {event.error_category ? <Tag color="volcano">{event.error_category}</Tag> : null}
        </Space>
        <Text className="replay-detail">{event.detail}</Text>
      </div>
    ),
  }));

  return (
    <Card className="surface-card" variant="borderless">
      <div className="panel-heading-row">
        <div>
          <Text className="panel-kicker">Execution</Text>
          <Title level={3} className="panel-title">
            Execution Dashboard
          </Title>
        </div>
        <Space wrap>
          <Button icon={<PlayCircleOutlined />} loading={replayLoading} onClick={handleLoadReplay}>
            Load Replay
          </Button>
          <Button
            icon={<DownloadOutlined />}
            loading={downloadLoading}
            onClick={handleDownloadReport}
          >
            Download Debug Report
          </Button>
        </Space>
      </div>
      <div className="execution-summary">
        <Row gutter={[12, 12]}>
          <Col xs={12} md={6}>
            <Statistic title="Trace steps" value={trace.length} />
          </Col>
          <Col xs={12} md={6}>
            <Statistic title="Tasks done" value={`${completedTasks}/${tasks.length}`} />
          </Col>
          <Col xs={12} md={6}>
            <Statistic title="Errors" value={erroredSteps} />
          </Col>
          <Col xs={12} md={6}>
            <Statistic title="Trace time" value={totalTraceDuration} precision={0} suffix="ms" />
          </Col>
        </Row>
        <Progress
          percent={progressPercent}
          size="small"
          status={erroredSteps ? "exception" : progressPercent === 100 ? "success" : "active"}
          showInfo={false}
        />
      </div>
      {replay ? (
        <Card className="replay-card" variant="borderless">
          <div className="panel-heading-row compact">
            <div>
              <Text className="panel-kicker">Replay</Text>
              <Title level={5} className="panel-title">
                Session Execution Replay
              </Title>
            </div>
            <Space wrap>
              <Tag color={replay.available ? "success" : "default"}>
                {replay.available ? "Available" : "Waiting for completed run"}
              </Tag>
              {replay.evaluation ? (
                <Tag color="blue">
                  Completion {Math.round(replay.evaluation.task_completion_rate * 100)}%
                </Tag>
              ) : null}
            </Space>
          </div>
          {replay.available && replayItems?.length ? (
            <Timeline className="replay-timeline" items={replayItems} />
          ) : (
            <Alert
              type="info"
              showIcon
              message="No replay yet"
              description="Run the agent once, then load the replay to inspect intent analysis, task graph creation, tool calls, and answer synthesis."
            />
          )}
        </Card>
      ) : null}
      <div className="dag-card">
        <div className="panel-heading-row compact">
          <div>
            <Text className="panel-kicker">DAG</Text>
            <Title level={5} className="panel-title">
              Task Dependency Graph
            </Title>
          </div>
          <Tag color={tasks.length ? "processing" : "default"}>{tasks.length} nodes</Tag>
        </div>
        {tasks.length ? (
          <>
            <div className="dag-node-grid">
              {tasks.map((task, index) => (
                <div className={`dag-node dag-node-${task.status}`} key={task.id}>
                  <div className="dag-node-index">{index + 1}</div>
                  <div className="dag-node-body">
                    <Text strong>{task.title}</Text>
                    <Text className="dag-node-id">{task.id}</Text>
                    <Space wrap>
                      <Tag color={task.status === "done" ? "success" : "warning"}>{task.status}</Tag>
                      <Tag color="geekblue">{task.tool}</Tag>
                    </Space>
                    <Text className="dag-node-deps">
                      {task.depends_on.length ? `Depends on ${task.depends_on.join(", ")}` : "Root task"}
                    </Text>
                  </div>
                </div>
              ))}
            </div>
            <div className="dag-edge-list">
              {taskEdges.length ? (
                taskEdges.map((edge) => (
                  <Tag key={`${edge.from}-${edge.to}`} color="blue">
                    {`${edge.from} -> ${edge.to}`}
                  </Tag>
                ))
              ) : (
                <Tag>No dependencies</Tag>
              )}
            </div>
          </>
        ) : (
          <Alert
            type="info"
            showIcon
            message="No task graph yet"
            description="Run the agent once to see the decomposed task DAG."
          />
        )}
      </div>
      <Row gutter={[18, 18]}>
        <Col xs={24} xl={12}>
          <Title level={5}>Trace Steps</Title>
          <List
            dataSource={trace}
            renderItem={(item: TraceStep) => (
              <List.Item className="list-item-card">
                <List.Item.Meta title={item.step} description={item.detail} />
                <Space wrap>
                  <Tag>{Math.round(item.duration_ms ?? 0)}ms</Tag>
                  {item.error_category ? <Tag color="volcano">{item.error_category}</Tag> : null}
                  <Tag color={item.status === "error" ? "error" : "processing"}>
                    {item.tool ?? item.status}
                  </Tag>
                </Space>
              </List.Item>
            )}
          />
        </Col>
        <Col xs={24} xl={12}>
          <Title level={5}>Task Nodes</Title>
          <List
            dataSource={tasks}
            renderItem={(task: TaskNode) => (
              <List.Item className="list-item-card">
                <List.Item.Meta title={task.title} description={task.tool} />
                <div className="task-tag-row">
                  <Tag color={task.status === "done" ? "success" : "warning"}>{task.status}</Tag>
                  <Tag>{task.depends_on.length ? task.depends_on.join(", ") : "No dependencies"}</Tag>
                </div>
              </List.Item>
            )}
          />
        </Col>
      </Row>
    </Card>
  );
}
