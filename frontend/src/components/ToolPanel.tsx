import { useState } from "react";
import { Button, Card, Col, Form, Input, InputNumber, Row, Space, Statistic, Tag, Typography, message } from "antd";

import { runTool } from "../lib/api";
import type { AppCopy } from "../lib/i18n";
import type { ProgressSnapshot, ReadyStatus, RuntimeStatus } from "../lib/types";

const { Text, Title } = Typography;

type ToolPanelProps = {
  copy: AppCopy["toolPanel"];
  toolsUsed: string[];
  lastIntent?: string | null;
  completedSteps: string[];
  runtimeStatus: RuntimeStatus | null;
  readyStatus: ReadyStatus | null;
  progressSnapshot?: ProgressSnapshot | null;
};

export function ToolPanel(props: ToolPanelProps) {
  const { copy, toolsUsed, lastIntent, completedSteps, runtimeStatus, readyStatus, progressSnapshot } = props;
  const [calendarLoading, setCalendarLoading] = useState(false);
  const [calendarResult, setCalendarResult] = useState("");
  const [calendarForm] = Form.useForm();
  const calendarDefaults = {
    title: copy.calendarDefaults.title,
    start: "2026-06-18T09:00:00",
    end: "2026-06-18T10:00:00",
    location: copy.calendarDefaults.location,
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
        message.error(response.error ?? copy.calendarFailed);
      }
    } catch (err) {
      message.error(err instanceof Error ? err.message : copy.calendarFailed);
    } finally {
      setCalendarLoading(false);
    }
  };

  return (
    <Card className="surface-card" variant="borderless">
      <Text className="panel-kicker">{copy.kicker}</Text>
      <Title level={3} className="panel-title">
        {copy.title}
      </Title>
      <Row gutter={[12, 12]} className="stat-grid-row">
        <Col span={8}>
          <Statistic title={copy.lastIntent} value={lastIntent ?? copy.none} />
        </Col>
        <Col span={8}>
          <Statistic title={copy.toolsUsed} value={toolsUsed.length} />
        </Col>
        <Col span={8}>
          <Statistic title={copy.completedSteps} value={completedSteps.length} />
        </Col>
      </Row>
      <div className="tag-cluster">
        {toolsUsed.length ? toolsUsed.map((tool) => <Tag key={tool}>{tool}</Tag>) : <Tag>{copy.noTools}</Tag>}
      </div>
      <div className="manual-tool-runner">
        <Text strong>{copy.calendarActions}</Text>
        <Form
          form={calendarForm}
          layout="vertical"
          className="calendar-action-form"
          initialValues={calendarDefaults}
        >
          <Row gutter={[10, 0]}>
            <Col xs={24} md={12}>
              <Form.Item name="title" label={copy.titleField}>
                <Input />
              </Form.Item>
            </Col>
            <Col xs={24} md={12}>
              <Form.Item name="location" label={copy.location}>
                <Input />
              </Form.Item>
            </Col>
            <Col xs={24} md={12}>
              <Form.Item name="start" label={copy.start}>
                <Input placeholder="2026-06-18T09:00:00" />
              </Form.Item>
            </Col>
            <Col xs={24} md={12}>
              <Form.Item name="end" label={copy.end}>
                <Input placeholder="2026-06-18T10:00:00" />
              </Form.Item>
            </Col>
            <Col xs={24} md={12}>
              <Form.Item name="reminder_minutes" label={copy.reminderMinutes}>
                <InputNumber min={0} className="full-width" />
              </Form.Item>
            </Col>
          </Row>
        </Form>
        <Space wrap>
          <Button loading={calendarLoading} onClick={() => void runCalendarAction("add_event")}>
            {copy.addEvent}
          </Button>
          <Button loading={calendarLoading} onClick={() => void runCalendarAction("check_conflict")}>
            {copy.checkConflict}
          </Button>
          <Button loading={calendarLoading} onClick={() => void runCalendarAction("list_events")}>
            {copy.listEvents}
          </Button>
        </Space>
        {calendarResult ? <pre className="tool-run-output">{calendarResult}</pre> : null}
      </div>
      {progressSnapshot ? (
        <div className="progress-snapshot">
          <div className="progress-snapshot-header">
            <Text strong>{copy.currentProgress}</Text>
            <Tag color={progressSnapshot.status === "completed" ? "success" : "processing"}>
              {progressSnapshot.status}
            </Tag>
          </div>
          <div className="progress-snapshot-body">
            <div className="runtime-note">{copy.step}: {progressSnapshot.current_step}</div>
            <div className="runtime-note">
              {copy.tool}: {progressSnapshot.current_tool ?? copy.none} | {copy.pending}: {" "}
              {progressSnapshot.pending_steps.length ? progressSnapshot.pending_steps.join(", ") : copy.none}
            </div>
            <div className="runtime-note">
              {copy.errors}: {progressSnapshot.errors.length ? progressSnapshot.errors.join("; ") : copy.none}
            </div>
          </div>
        </div>
      ) : null}
      {readyStatus ? (
        <div className="readiness-strip">
          <Tag color={readyStatus.ready ? "success" : "warning"}>
            {copy.stackReady}: {readyStatus.ready ? copy.yes : copy.no}
          </Tag>
          {Object.entries(readyStatus.checks).map(([key, value]) => (
            <Tag color={value ? "processing" : "default"} key={key}>
              {key}: {value ? copy.ok : copy.missing}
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
            <Tag color={runtimeStatus.map_ready ? "success" : "default"}>
              Map: {runtimeStatus.map_provider}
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
            <div className="runtime-note">{runtimeStatus.map_message}</div>
          </div>
        </>
      ) : null}
    </Card>
  );
}
