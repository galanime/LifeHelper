# LifeHelper 项目协作规则

## 产品北极星

将 LifeHelper 打造成可公开展示的 `Agent Observatory`：用户既能运行生活场景 Agent，也能直观看到意图、任务依赖、工具调用、重试、证据、回放和评估。主界面首先是可操作的运行实验室，不再是长营销页或组件卡片墙。

## 项目地图

- `backend/app/`：FastAPI API、Agent 编排、工具、会话、队列、评估与调试报告。
- `backend/tests/`：后端契约和回归测试。
- `frontend/src/App.tsx`：应用编排层；避免继续堆积大段展示逻辑。
- `frontend/src/components/`：可复用工作台模块。
- `frontend/src/hooks/useAgent.ts`：异步提交、轮询与进度状态。
- `frontend/src/lib/`：API、类型和国际化。
- `docs/`：架构、公开边界、演示与验证说明。

## Windows 命令

```powershell
cd backend
py -3 -m pytest -q
py -3 -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```powershell
cd frontend
npm.cmd run build
npm.cmd run dev -- --host 127.0.0.1 --port 5173
```

完整本地验证参考 `RUNBOOK.md`。

## UI 与交互约定

- 视觉方向：暖白工作区、深墨色导航、青色执行流、绿色成功、琥珀色人工检查、红色错误。
- 首屏必须直接进入工作台，在 1440x900 内同时看到 Composer、执行图和 Inspector 的核心关系。
- DAG 节点选择必须联动 Trace、Inspector 和输出；回放控制必须能表达执行时序。
- 支持 Overview、Run Lab、Sessions、Evaluations、Tools、Runtime 六个信息域，但优先复用单壳、多模块切换，避免重复页面。
- 所有交互需覆盖 loading、empty、error、partial、mock/live 状态；不允许只设计成功态。
- 所有图标按钮必须有可访问名称；键盘焦点清晰；避免无意义渐变、过量玻璃卡片和超大营销标题。
- 验收视口至少包括 1440x900、1024x768、390x844。
- Runtime 只展示 readiness 和安全的配置来源，不显示凭据值、私人 URL 或本机敏感路径。

## 工程约定

- 保留 mock-first 的公开演示能力，不要求外部服务才能走通主流程。
- 前后端类型和响应契约同步修改；修复实现时同时更新相应测试。
- 保留用户现有改动；禁止 reset、checkout 覆盖或大范围机械重写。
- React 组件按领域拆分；App 负责状态编排，组件负责展示与局部交互。
- 新依赖必须有明确收益，并记录构建体积与安全审计影响。

## 完成定义

- 后端测试、前端构建、浏览器主流程和三档响应式验收通过。
- 无错误覆盖层、无未处理控制台错误、无明显布局溢出。
- 2-3 分钟面试路径可从场景模板运行到 DAG、节点证据、回放、评估和报告。
- `handoff-current.md`、`.codex/loop/` 与 `.codex/evals/` 记录实际结果和剩余边界。

