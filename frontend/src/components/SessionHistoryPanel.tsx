import { Card, Empty, List, Typography } from "antd";

import type { AppCopy } from "../lib/i18n";
import type { SessionSnapshot } from "../lib/types";

const { Text, Title } = Typography;

type SessionHistoryPanelProps = {
  copy: AppCopy["history"];
  session: SessionSnapshot | null;
};

export function SessionHistoryPanel({ copy, session }: SessionHistoryPanelProps) {
  return (
    <Card className="surface-card" variant="borderless">
      <Text className="panel-kicker">{copy.kicker}</Text>
      <Title level={3} className="panel-title">
        {copy.title}
      </Title>
      {!session || !session.messages.length ? (
        <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description={copy.empty} />
      ) : (
        <List
          dataSource={session.messages}
          renderItem={(entry: string, index: number) => (
            <List.Item className="list-item-card">
              <List.Item.Meta title={`${copy.message} ${index + 1}`} description={entry} />
            </List.Item>
          )}
        />
      )}
    </Card>
  );
}
