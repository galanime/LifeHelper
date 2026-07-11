import { Card, Col, Progress, Row, Space, Tag, Typography } from "antd";

import type { AppCopy } from "../lib/i18n";
import type { DemoReadiness, DemoReadinessItem } from "../lib/types";

const { Text, Title } = Typography;

type DemoReadinessPanelProps = {
  copy: AppCopy["readiness"];
  readiness: DemoReadiness | null;
};

function statusColor(status: DemoReadinessItem["status"]) {
  if (status === "ready") {
    return "success";
  }
  if (status === "partial") {
    return "warning";
  }
  return "default";
}

export function DemoReadinessPanel({ copy, readiness }: DemoReadinessPanelProps) {
  if (!readiness) {
    return null;
  }

  return (
    <Card className="surface-card" variant="borderless">
      <div className="panel-heading-row">
        <div>
          <Text className="panel-kicker">{copy.kicker}</Text>
          <Title level={3} className="panel-title">
            {copy.title}
          </Title>
        </div>
        <div className="readiness-score">
          <Progress
            type="circle"
            size={78}
            percent={Math.round(readiness.overall_completion * 100)}
          />
        </div>
      </div>
      <Row gutter={[12, 12]} className="readiness-card-grid">
        {readiness.items.map((item) => (
          <Col xs={24} md={12} xl={8} key={item.area}>
            <div className="readiness-card">
              <Space wrap>
                <Text strong>{item.area}</Text>
                <Tag color={statusColor(item.status)}>{item.status}</Tag>
              </Space>
              <Progress percent={Math.round(item.completion * 100)} size="small" />
              <Text className="readiness-summary">{item.summary}</Text>
              {item.next_step ? <Text className="readiness-next">{copy.next}: {item.next_step}</Text> : null}
            </div>
          </Col>
        ))}
      </Row>
    </Card>
  );
}
