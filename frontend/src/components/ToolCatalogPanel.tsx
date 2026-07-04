import { useState } from "react";
import { Button, Card, Input, List, Space, Tag, Typography, message } from "antd";

import { runTool } from "../lib/api";
import type { ToolItem } from "../lib/types";

const { Text, Title } = Typography;

type ToolCatalogPanelProps = {
  tools: ToolItem[];
};

export function ToolCatalogPanel({ tools }: ToolCatalogPanelProps) {
  const [manualInputs, setManualInputs] = useState<Record<string, string>>({});
  const [manualResults, setManualResults] = useState<Record<string, string>>({});
  const [runningTool, setRunningTool] = useState<string | null>(null);

  const runCatalogTool = async (tool: ToolItem) => {
    const prompt = manualInputs[tool.name] || samplePromptForTool(tool.name);
    setRunningTool(tool.name);
    try {
      const response = await runTool({
        tool_name: tool.name,
        action: tool.name === "calendar_manager" ? "list_events" : "run",
        params:
          tool.name === "note_generator"
            ? { content: prompt }
            : { query: prompt, request: prompt },
      });
      setManualResults((current) => ({
        ...current,
        [tool.name]: response.error ?? response.output,
      }));
      if (response.status === "error") {
        message.error(response.error ?? `${tool.name} failed`);
      }
    } catch (err) {
      message.error(err instanceof Error ? err.message : `${tool.name} failed`);
    } finally {
      setRunningTool(null);
    }
  };

  return (
    <Card className="surface-card" variant="borderless">
      <Text className="panel-kicker">Catalog</Text>
      <Title level={3} className="panel-title">
        Available Tools
      </Title>
      <List
        itemLayout="vertical"
        dataSource={tools}
        renderItem={(tool: ToolItem) => (
          <List.Item className="list-item-card">
            <List.Item.Meta
              title={
                <div className="list-item-heading">
                  <span>{tool.name}</span>
                  <Tag color="blue">{tool.category}</Tag>
                </div>
              }
              description={tool.description}
            />
            <Tag>{tool.status}</Tag>
            <div className="catalog-tool-runner">
              <Space.Compact className="full-width">
                <Input
                  value={manualInputs[tool.name] ?? ""}
                  placeholder={samplePromptForTool(tool.name)}
                  onChange={(event) =>
                    setManualInputs((current) => ({
                      ...current,
                      [tool.name]: event.target.value,
                    }))
                  }
                />
                <Button loading={runningTool === tool.name} onClick={() => void runCatalogTool(tool)}>
                  Run
                </Button>
              </Space.Compact>
              {manualResults[tool.name] ? (
                <pre className="tool-run-output">{manualResults[tool.name]}</pre>
              ) : null}
            </div>
          </List.Item>
        )}
      />
    </Card>
  );
}

function samplePromptForTool(toolName: string): string {
  const samples: Record<string, string> = {
    web_search: "Shanghai weekend trip ideas",
    calendar_manager: "List current calendar events",
    weather_lookup: "Shanghai weekend weather",
    route_planner: "Bund to Xintiandi by transit",
    food_recommender: "Coffee and dinner near the Bund",
    deal_finder: "Brunch coupon comparison",
    image_inspector: "Screenshot of a travel planning app",
    note_generator: "Summarize this manual tool run.",
  };
  return samples[toolName] ?? "Try this tool with a short request";
}
