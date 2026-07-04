import {
  Alert,
  App as AntApp,
  Button,
  Card,
  Col,
  ConfigProvider,
  Layout,
  Progress,
  Row,
  Space,
  Spin,
  Tag,
  Typography,
} from "antd";
import { AuditOutlined, ClusterOutlined, RobotOutlined, ThunderboltOutlined } from "@ant-design/icons";

import { ChatPanel } from "./components/ChatPanel";
import { DemoReadinessPanel } from "./components/DemoReadinessPanel";
import { EvaluationPanel } from "./components/EvaluationPanel";
import { ResultPanel } from "./components/ResultPanel";
import { SessionHistoryPanel } from "./components/SessionHistoryPanel";
import { ToolCatalogPanel } from "./components/ToolCatalogPanel";
import { ToolPanel } from "./components/ToolPanel";
import { TracePanel } from "./components/TracePanel";
import { useAgent } from "./hooks/useAgent";

const { Header, Content } = Layout;
const { Title, Paragraph, Text } = Typography;

export function App() {
  const {
    message,
    setMessage,
    result,
    session,
    tools,
    runtimeStatus,
    readyStatus,
    evaluationDashboard,
    demoReadiness,
    progressSnapshot,
    loading,
    bootLoading,
    error,
    queueState,
    submit,
    refreshEvaluations,
  } = useAgent();

  const completionPercent = result
    ? Math.round(result.evaluation.task_completion_rate * 100)
    : queueState.status === "completed"
      ? 100
      : queueState.status === "running"
        ? 68
        : queueState.status === "queued"
          ? 24
          : 0;
  const toolFitPercent = result
    ? Math.round(result.evaluation.tool_selection_accuracy * 100)
    : readyStatus?.ready
      ? 100
      : 0;
  const traceStepCount = result?.trace.length ?? progressSnapshot?.trace_tail.length ?? 0;
  const taskDoneCount = result?.evaluation.completed_tasks ?? progressSnapshot?.completed_steps.length ?? 0;
  const taskTotalCount = result?.evaluation.total_tasks ?? result?.tasks.length ?? 0;
  const readinessPercent = demoReadiness ? Math.round(demoReadiness.overall_completion * 100) : readyStatus?.ready ? 100 : 0;
  const stackReadyLabel = readyStatus?.ready ? "Stack ready" : bootLoading ? "Booting stack" : "Needs config";
  const runStatusLabel = queueState.status === "idle" ? "Ready" : queueState.status;
  const runStatusColor =
    queueState.status === "failed" || queueState.status === "missing"
      ? "error"
      : queueState.status === "completed"
        ? "success"
        : queueState.status === "idle"
          ? "default"
          : "processing";
  const activeStep = progressSnapshot?.current_step ?? (result ? "final" : "awaiting request");
  const activeTool = progressSnapshot?.current_tool ?? (result?.tools_used.length ? result.tools_used[result.tools_used.length - 1] : "waiting");
  const lastIntent = result?.intent ?? session?.last_intent ?? "not detected";
  const runLatency = result ? `${Math.round(result.evaluation.response_time_ms)}ms` : "waiting";
  const toolsReadyCount = tools.filter((tool) => tool.status === "ready").length;
  const reliabilityLabel = result?.errors?.length ? "Needs review" : result ? "Verified run" : "Demo ready";

  return (
    <ConfigProvider
      theme={{
        token: {
          colorPrimary: "#2563eb",
          colorInfo: "#2563eb",
          colorSuccess: "#16a34a",
          colorWarning: "#f59e0b",
          colorBgBase: "#eef3f8",
          colorTextBase: "#0f172a",
          borderRadius: 18,
          fontFamily: `"Geist", "Segoe UI", "PingFang SC", sans-serif`,
        },
      }}
    >
      <AntApp>
        <Layout className="app-shell">
          <Header className="app-header">
            <div className="header-block">
              <Space size={16} align="center">
                <div className="brand-mark">
                  <RobotOutlined />
                </div>
                <div>
                  <Text className="brand-kicker">Agent Workflow Studio</Text>
                  <Title level={3} className="brand-title">
                    LifeHelper
                  </Title>
                </div>
              </Space>
            </div>
            <Space wrap size={[10, 10]} className="header-actions">
              <Tag className="header-tag header-tag-live">{stackReadyLabel}</Tag>
              <Tag className="header-tag">Queue · {runtimeStatus?.queue_mode ?? "loading"}</Tag>
              <Tag className="header-tag">Provider · {runtimeStatus?.llm_provider ?? "loading"}</Tag>
            </Space>
          </Header>

          <Content className="app-content saas-content">
            <Card className="mission-card" variant="borderless">
              <div className="mission-grid">
                <div className="mission-brief">
                  <Tag className="hero-badge" icon={<ThunderboltOutlined />}>
                    AI Agent Mission Control
                  </Tag>
                  <Title className="hero-title">Run, trace, and audit every LifeHelper agent task.</Title>
                  <Paragraph className="hero-copy">
                    A portfolio-ready control center that turns one user request into intent analysis,
                    task DAG, tool execution, replay, and measurable reliability evidence.
                  </Paragraph>
                  <Space wrap size={[12, 12]} className="mission-actions">
                    <Button type="primary" size="large" onClick={submit} loading={loading}>
                      Run Agent
                    </Button>
                    <Tag className="session-pill">Session · {session?.session_id ?? "demo-session"}</Tag>
                  </Space>
                  <div className="narrative-rail">
                    <div className="narrative-step">
                      <span>01</span>
                      <div>
                        <strong>Intake</strong>
                        <Text>Capture request and infer intent.</Text>
                      </div>
                    </div>
                    <div className="narrative-step">
                      <span>02</span>
                      <div>
                        <strong>Execute</strong>
                        <Text>Build task graph and call tools.</Text>
                      </div>
                    </div>
                    <div className="narrative-step">
                      <span>03</span>
                      <div>
                        <strong>Audit</strong>
                        <Text>Replay trace and score reliability.</Text>
                      </div>
                    </div>
                  </div>
                </div>

                <div className="ops-panel">
                  <div className="ops-panel-top">
                    <Space size={10}>
                      <span className="signal-dot" />
                      <Text strong>Live run status</Text>
                    </Space>
                    <Tag color={runStatusColor}>{runStatusLabel}</Tag>
                  </div>
                  <div className="ops-command-card">
                    <Text className="metric-label">Current step</Text>
                    <Title level={4} className="ops-step-title">
                      {activeStep}
                    </Title>
                    <Text className="metric-note">Active tool: {activeTool}</Text>
                  </div>
                  <div className="ops-score-grid">
                    <div className="ops-score-card ops-score-card-primary">
                      <Text className="metric-label">Task completion</Text>
                      <strong>{completionPercent}%</strong>
                      <Progress percent={completionPercent} size="small" showInfo={false} />
                    </div>
                    <div className="ops-score-card">
                      <Text className="metric-label">Tool fit</Text>
                      <strong>{toolFitPercent}%</strong>
                      <Progress percent={toolFitPercent} size="small" showInfo={false} />
                    </div>
                    <div className="ops-score-card">
                      <Text className="metric-label">Demo readiness</Text>
                      <strong>{readinessPercent}%</strong>
                      <Progress percent={readinessPercent} size="small" showInfo={false} />
                    </div>
                  </div>
                  <div className="audit-strip">
                    <div>
                      <Text>Trace steps</Text>
                      <strong>{traceStepCount}</strong>
                    </div>
                    <div>
                      <Text>Tasks done</Text>
                      <strong>
                        {taskDoneCount}/{taskTotalCount || 0}
                      </strong>
                    </div>
                    <div>
                      <Text>Latency</Text>
                      <strong>{runLatency}</strong>
                    </div>
                    <div>
                      <Text>Evidence</Text>
                      <strong>{reliabilityLabel}</strong>
                    </div>
                  </div>
                </div>
              </div>
            </Card>

            <div className="command-strip">
              <div className="command-tile command-tile-ready">
                <Text className="metric-label">Runtime</Text>
                <strong>{stackReadyLabel}</strong>
                <Text>{runtimeStatus?.queue_message ?? "Loading runtime queue state..."}</Text>
              </div>
              <div className="command-tile">
                <Text className="metric-label">Intent</Text>
                <strong>{lastIntent}</strong>
                <Text>Latest detected user goal.</Text>
              </div>
              <div className="command-tile">
                <Text className="metric-label">Tool catalog</Text>
                <strong>
                  {toolsReadyCount}/{tools.length || 0} ready
                </strong>
                <Text>Manual tool runs stay available for demos.</Text>
              </div>
              <div className="command-tile">
                <Text className="metric-label">Audit path</Text>
                <strong>
                  <AuditOutlined /> Replay + report
                </strong>
                <Text>Use trace replay to explain decisions.</Text>
              </div>
            </div>

            {bootLoading ? (
              <Card className="status-card hero-surface" variant="borderless">
                <Space>
                  <Spin />
                  <Text>Loading tools and session state...</Text>
                </Space>
              </Card>
            ) : null}

            {error ? (
              <Alert
                className="status-alert"
                type="error"
                message="Request Error"
                description={error}
                showIcon
              />
            ) : null}

            <div className="section-heading">
              <Tag icon={<ClusterOutlined />}>Operator workflow</Tag>
              <Title level={2}>Submit a request, then inspect the evidence trail.</Title>
              <Text>Input and output stay side by side so the interview story is easy to follow.</Text>
            </div>

            <div className="dashboard-stack">
              <Row gutter={[24, 24]} align="top" className="operator-row">
                <Col xs={24} xxl={10}>
                  <ChatPanel
                    message={message}
                    loading={loading}
                    queueState={queueState}
                    onMessageChange={setMessage}
                    onSubmit={submit}
                  />
                </Col>
                <Col xs={24} xxl={14}>
                  <ResultPanel
                    result={result}
                    queueState={queueState}
                    onScoreSubmitted={refreshEvaluations}
                  />
                </Col>
              </Row>

              <div className="section-heading section-heading-compact">
                <Tag>Execution stage</Tag>
                <Title level={2}>Trace, DAG, replay, and debug report are the main stage.</Title>
              </div>

              <TracePanel
                trace={result?.trace ?? []}
                tasks={result?.tasks ?? []}
                sessionId={session?.session_id ?? "demo-session"}
              />

              <div className="section-heading section-heading-compact">
                <Tag>Supporting systems</Tag>
                <Title level={2}>Runtime state, manual tools, demo readiness, and evaluation history.</Title>
              </div>

              <Row gutter={[24, 24]} align="top">
                <Col xs={24} xxl={10}>
                  <ToolPanel
                    toolsUsed={result?.tools_used ?? []}
                    lastIntent={session?.last_intent}
                    completedSteps={session?.completed_steps ?? []}
                    runtimeStatus={runtimeStatus}
                    readyStatus={readyStatus}
                    progressSnapshot={progressSnapshot}
                  />
                </Col>
                <Col xs={24} xxl={14}>
                  <ToolCatalogPanel tools={tools} />
                </Col>
              </Row>

              <Row gutter={[24, 24]} align="top">
                <Col xs={24} xl={16}>
                  <DemoReadinessPanel readiness={demoReadiness} />
                </Col>
                <Col xs={24} xl={8}>
                  <SessionHistoryPanel session={session} />
                </Col>
              </Row>

              <EvaluationPanel dashboard={evaluationDashboard} />
            </div>
          </Content>
        </Layout>
      </AntApp>
    </ConfigProvider>
  );
}
