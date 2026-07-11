import { useEffect, useState } from "react";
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
import type { AppCopy } from "../lib/i18n";
import type { ReplayEvent, SessionReplay, TaskNode, TraceStep } from "../lib/types";

const { Text, Title } = Typography;

type TracePanelProps = {
  copy: AppCopy["trace"];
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
  anchor.style.display = "none";
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 0);
}

export function TracePanel({ copy, trace, tasks, sessionId }: TracePanelProps) {
  const [downloadLoading, setDownloadLoading] = useState(false);
  const [replayLoading, setReplayLoading] = useState(false);
  const [replay, setReplay] = useState<SessionReplay | null>(null);

  useEffect(() => {
    setReplay(null);
  }, [sessionId]);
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
      message.error(err instanceof Error ? err.message : copy.downloadFailed);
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
        message.info(copy.replayUnavailable);
      }
    } catch (err) {
      message.error(err instanceof Error ? err.message : copy.replayFailed);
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
          <Text className="panel-kicker">{copy.kicker}</Text>
          <Title level={3} className="panel-title">
            {copy.title}
          </Title>
        </div>
        <Space wrap>
          <Button icon={<PlayCircleOutlined />} loading={replayLoading} onClick={handleLoadReplay}>
            {copy.loadReplay}
          </Button>
          <Button
            icon={<DownloadOutlined />}
            loading={downloadLoading}
            onClick={handleDownloadReport}
          >
            {copy.downloadReport}
          </Button>
        </Space>
      </div>
      <div className="execution-summary">
        <Row gutter={[12, 12]}>
          <Col xs={12} md={6}>
            <Statistic title={copy.traceSteps} value={trace.length} />
          </Col>
          <Col xs={12} md={6}>
            <Statistic title={copy.tasksDone} value={`${completedTasks}/${tasks.length}`} />
          </Col>
          <Col xs={12} md={6}>
            <Statistic title={copy.errors} value={erroredSteps} />
          </Col>
          <Col xs={12} md={6}>
            <Statistic title={copy.traceTime} value={totalTraceDuration} precision={0} suffix="ms" />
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
              <Text className="panel-kicker">{copy.replayKicker}</Text>
              <Title level={5} className="panel-title">
                {copy.replayTitle}
              </Title>
            </div>
            <Space wrap>
              <Tag color={replay.available ? "success" : "default"}>
                {replay.available ? copy.available : copy.waitingRun}
              </Tag>
              {replay.evaluation ? (
                <Tag color="blue">
                  {copy.completion} {Math.round(replay.evaluation.task_completion_rate * 100)}%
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
              message={copy.noReplay}
              description={copy.noReplayDescription}
            />
          )}
        </Card>
      ) : null}
      <div className="dag-card">
        <div className="panel-heading-row compact">
          <div>
            <Text className="panel-kicker">{copy.dagKicker}</Text>
            <Title level={5} className="panel-title">
              {copy.dagTitle}
            </Title>
          </div>
          <Tag color={tasks.length ? "processing" : "default"}>
            {tasks.length} {copy.nodes}
          </Tag>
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
                      {task.depends_on.length ? `${copy.dependsOn} ${task.depends_on.join(", ")}` : copy.rootTask}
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
                <Tag>{copy.noDependencies}</Tag>
              )}
            </div>
          </>
        ) : (
          <Alert
            type="info"
            showIcon
            message={copy.emptyDag}
            description={copy.emptyDagDescription}
          />
        )}
      </div>
      <Row gutter={[18, 18]}>
        <Col xs={24} xl={12}>
          <Title level={5}>{copy.traceSteps}</Title>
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
          <Title level={5}>{copy.dagTitle}</Title>
          <List
            dataSource={tasks}
            renderItem={(task: TaskNode) => (
              <List.Item className="list-item-card">
                <List.Item.Meta title={task.title} description={task.tool} />
                <div className="task-tag-row">
                  <Tag color={task.status === "done" ? "success" : "warning"}>{task.status}</Tag>
                  <Tag>{task.depends_on.length ? task.depends_on.join(", ") : copy.noDependencies}</Tag>
                </div>
              </List.Item>
            )}
          />
        </Col>
      </Row>
    </Card>
  );
}
