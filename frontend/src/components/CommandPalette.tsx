import { useMemo, useRef, useState } from "react";
import { Input, Modal } from "antd";
import type { InputRef } from "antd";
import { CodeOutlined, SearchOutlined } from "@ant-design/icons";

import type { WorkspaceId } from "../lib/uiTypes";

type CommandPaletteProps = {
  locale: "en" | "zh";
  open: boolean;
  scenarios: string[];
  onClose: () => void;
  onNavigate: (workspace: WorkspaceId) => void;
  onSelectScenario: (scenario: string) => void;
};

const NAV_COMMANDS: Array<{ id: WorkspaceId; zh: string; en: string; hintZh: string; hintEn: string }> = [
  { id: "run", zh: "进入运行实验室", en: "Open run lab", hintZh: "Composer、执行图和检查器", hintEn: "Composer, graph, and inspector" },
  { id: "sessions", zh: "打开当前会话回放", en: "Open current-session replay", hintZh: "Trace、DAG 与调试报告", hintEn: "Trace, DAG, and debug report" },
  { id: "tools", zh: "打开工具沙箱", en: "Open tool sandbox", hintZh: "运行并检查单个工具", hintEn: "Run and inspect individual tools" },
  { id: "evaluations", zh: "查看评估", en: "Open evaluations", hintZh: "成功率、延迟与人工评分", hintEn: "Success, latency, and human ratings" },
  { id: "overview", zh: "返回总览", en: "Open overview", hintZh: "运行、会话与就绪度摘要", hintEn: "Runs, sessions, and readiness" },
  { id: "runtime", zh: "检查运行环境", en: "Inspect runtime", hintZh: "Mock/Live、队列与存储状态", hintEn: "Mock/live, queue, and storage" },
];

export function CommandPalette({ locale, open, scenarios, onClose, onNavigate, onSelectScenario }: CommandPaletteProps) {
  const [query, setQuery] = useState("");
  const inputRef = useRef<InputRef>(null);
  const isZh = locale === "zh";
  const normalizedQuery = query.trim().toLowerCase();
  const filteredNavigation = useMemo(
    () =>
      NAV_COMMANDS.filter((command) =>
        `${command.zh} ${command.en} ${command.hintZh} ${command.hintEn}`.toLowerCase().includes(normalizedQuery),
      ),
    [normalizedQuery],
  );
  const filteredScenarios = scenarios.filter((scenario) => scenario.toLowerCase().includes(normalizedQuery));

  return (
    <Modal
      className="command-palette-modal"
      open={open}
      footer={null}
      width={680}
      onCancel={onClose}
      afterOpenChange={(visible) => {
        if (visible) {
          inputRef.current?.focus();
        } else {
          setQuery("");
        }
      }}
      title={
        <div className="command-palette-title">
          <CodeOutlined />
          <span>{isZh ? "命令中心" : "Command center"}</span>
          <kbd>Ctrl K</kbd>
        </div>
      }
    >
      <Input
        ref={inputRef}
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        prefix={<SearchOutlined />}
        placeholder={isZh ? "搜索工作区、工具或演示场景" : "Search workspaces, tools, or demo scenarios"}
      />
      <div className="command-group">
        <span>{isZh ? "工作区" : "Workspaces"}</span>
        {filteredNavigation.map((command) => (
          <button
            type="button"
            className="command-row"
            key={command.id}
            onClick={() => {
              onNavigate(command.id);
              onClose();
            }}
          >
            <strong>{isZh ? command.zh : command.en}</strong>
            <small>{isZh ? command.hintZh : command.hintEn}</small>
          </button>
        ))}
      </div>
      <div className="command-group">
        <span>{isZh ? "演示场景" : "Demo scenarios"}</span>
        {filteredScenarios.map((scenario) => (
          <button
            type="button"
            className="command-row"
            key={scenario}
            onClick={() => {
              onSelectScenario(scenario);
              onNavigate("run");
              onClose();
            }}
          >
            <strong>{scenario}</strong>
            <small>{isZh ? "填入 Composer，确认后运行" : "Load into the composer, then run"}</small>
          </button>
        ))}
      </div>
    </Modal>
  );
}
