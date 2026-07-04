import { Card, Empty, List, Typography } from "antd";

import type { SessionSnapshot } from "../lib/types";

const { Text, Title } = Typography;

type SessionHistoryPanelProps = {
  session: SessionSnapshot | null;
};

export function SessionHistoryPanel({ session }: SessionHistoryPanelProps) {
  return (
    <Card className="surface-card" variant="borderless">
      <Text className="panel-kicker">History</Text>
      <Title level={3} className="panel-title">
        Session Snapshot
      </Title>
      {!session || !session.messages.length ? (
        <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="No session messages yet." />
      ) : (
        <List
          dataSource={session.messages}
          renderItem={(entry: string, index: number) => (
            <List.Item className="list-item-card">
              <List.Item.Meta title={`Message ${index + 1}`} description={entry} />
            </List.Item>
          )}
        />
      )}
    </Card>
  );
}
