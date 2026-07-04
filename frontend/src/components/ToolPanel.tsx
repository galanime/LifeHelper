import { useState } from "react";
import { Button, Card, Col, Form, Input, InputNumber, Row, Space, Statistic, Tag, Typography, message } from "antd";

import { runTool } from "../lib/api";
import type { ProgressSnapshot, ReadyStatus, RuntimeStatus } from "../lib/types";

const { Text, Title } = Typography;

type ToolPanelProps = {
  toolsUsed: string[];
  lastIntent?: string | null;
  completedSteps: string[];
  runtimeStatus: RuntimeStatus | null;
  readyStatus: ReadyStatus | null;
  progressSnapshot?: ProgressSnapshot | null;
};

export function ToolPanel(props: ToolPanelProps) {
  const { toolsUsed, lastIntent, completedSteps, runtimeStatus, readyStatus, progressSnapshot } = props;
  const [calendarLoading, setCalendarLoading] = useState(false);
  const [calendarResult, setCalendarResult] = useState("");
  const [calendarForm] = Form.useForm();
  const calendarDefaults = {
    title: "Portfolio review",
    start: "2026-06-18T09:00:00",
    end: "2026-06-18T10:00:00",
    location: "Home desk",
    reminder_minutes: 20,
  };

  const runCalendarAction = async (action: "add_event" | "check_conflict" | "list_events") => {
    setCalendarLoading(true);
    try {
      const values = calendarForm.getFieldsValue();
      const response = await runTool({
        tool_name: "calendar_manager",
        action,
        params: values,
      });
      setCalendarResult(response.error ?? response.output);
      if (response.status === "error") {
        message.error(response.error ?? "Calendar action failed");
      }
    } catch (err) {
      message.error(err instanceof Error ? err.message : "Calendar action failed");
    } finally {
      setCalendarLoading(false);
    }
  };

  return (
    <Card className="surface-card" variant="borderless">
      <Text className="panel-kicker">State</Text>
      <Title level={3} className="panel-title">
        Tool And Session Status
      </Title>
      <Row gutter={[12, 12]} className="stat-grid-row">
        <Col span={8}>
          <Statistic title="Last intent" value={lastIntent ?? "none"} />
        </Col>
        <Col span={8}>
          <Statistic title="Tools used" value={toolsUsed.length} />
        </Col>
        <Col span={8}>
          <Statistic title="Completed steps" value={completedSteps.length} />
        </Col>
      </Row>
      <div className="tag-cluster">
        {toolsUsed.length ? toolsUsed.map((tool) => <Tag key={tool}>{tool}</Tag>) : <Tag>No tools yet</Tag>}
      </div>
      <div className="manual-tool-runner">
        <Text strong>Calendar quick actions</Text>
        <Form
          form={calendarForm}
          layout="vertical"
          className="calendar-action-form"
          initialValues={calendarDefaults}
        >
          <Row gutter={[10, 0]}>
            <Col xs={24} md={12}>
              <Form.Item name="title" label="Title">
                <Input />
              </Form.Item>
            </Col>
            <Col xs={24} md={12}>
              <Form.Item name="location" label="Location">
                <Input />
              </Form.Item>
            </Col>
            <Col xs={24} md={12}>
              <Form.Item name="start" label="Start">
                <Input placeholder="2026-06-18T09:00:00" />
              </Form.Item>
            </Col>
            <Col xs={24} md={12}>
              <Form.Item name="end" label="End">
                <Input placeholder="2026-06-18T10:00:00" />
              </Form.Item>
            </Col>
            <Col xs={24} md={12}>
              <Form.Item name="reminder_minutes" label="Reminder minutes">
                <InputNumber min={0} className="full-width" />
              </Form.Item>
            </Col>
          </Row>
        </Form>
        <Space wrap>
          <Button loading={calendarLoading} onClick={() => void runCalendarAction("add_event")}>
            Add Event
          </Button>
          <Button loading={calendarLoading} onClick={() => void runCalendarAction("check_conflict")}>
            Check Conflict
          </Button>
          <Button loading={calendarLoading} onClick={() => void runCalendarAction("list_events")}>
            List Events
          </Button>
        </Space>
        {calendarResult ? <pre className="tool-run-output">{calendarResult}</pre> : null}
      </div>
      {progressSnapshot ? (
        <div className="progress-snapshot">
          <div className="progress-snapshot-header">
            <Text strong>Current progress</Text>
            <Tag color={progressSnapshot.status === "completed" ? "success" : "processing"}>
              {progressSnapshot.status}
            </Tag>
          </div>
          <div className="progress-snapshot-body">
            <div className="runtime-note">Step: {progressSnapshot.current_step}</div>
            <div className="runtime-note">
              Tool: {progressSnapshot.current_tool ?? "none"} | Pending:{" "}
              {progressSnapshot.pending_steps.length ? progressSnapshot.pending_steps.join(", ") : "none"}
            </div>
            <div className="runtime-note">
              Errors: {progressSnapshot.errors.length ? progressSnapshot.errors.join("; ") : "none"}
            </div>
          </div>
        </div>
      ) : null}
      {readyStatus ? (
        <div className="readiness-strip">
          <Tag color={readyStatus.ready ? "success" : "warning"}>
            Stack Ready: {readyStatus.ready ? "yes" : "no"}
          </Tag>
          {Object.entries(readyStatus.checks).map(([key, value]) => (
            <Tag color={value ? "processing" : "default"} key={key}>
              {key}: {value ? "ok" : "missing"}
            </Tag>
          ))}
        </div>
      ) : null}
      {runtimeStatus ? (
        <>
          <div className="runtime-grid">
            <Tag color={runtimeStatus.llm_ready ? "success" : "default"}>
              LLM: {runtimeStatus.llm_provider}
            </Tag>
            <Tag color={runtimeStatus.search_ready ? "success" : "default"}>
              Search: {runtimeStatus.search_provider}
            </Tag>
            <Tag color={runtimeStatus.weather_ready ? "success" : "default"}>
              Weather: {runtimeStatus.weather_provider}
            </Tag>
            <Tag color={runtimeStatus.session_ready ? "processing" : "warning"}>
              Session: {runtimeStatus.session_backend}
            </Tag>
            <Tag color={runtimeStatus.queue_mode === "celery" ? "processing" : "default"}>
              Queue: {runtimeStatus.queue_mode}
            </Tag>
            <Tag color={runtimeStatus.auth_enabled ? "error" : "default"}>
              Auth: {runtimeStatus.auth_enabled ? "enabled" : "disabled"}
            </Tag>
          </div>
          <div className="runtime-notes">
            {readyStatus?.messages.map((message) => (
              <div className="runtime-note" key={message}>
                {message}
              </div>
            ))}
            <div className="runtime-note">{runtimeStatus.llm_message}</div>
          </div>
        </>
      ) : null}
    </Card>
  );
}
