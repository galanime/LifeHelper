# LifeHelper 展示与验证说明

## 1. 项目定位

`LifeHelper` 是一个用于作品集展示和本地面试讲解的全栈 Agent 工程原型。

它不是单纯的聊天壳，而是把以下链路组织成可观察、可验证、可扩展的工程系统：

- 用户请求输入
- 意图识别
- 任务拆解
- 工具调度与执行
- 最终回答合成
- 会话状态持久化
- 执行回放 / 调试报告 / 评测面板

当前项目结构：

- 后端：FastAPI
- 前端：React + TypeScript + Vite + Ant Design
- 模型接入：OpenAI-compatible provider abstraction
- 可选扩展：Redis / PostgreSQL / Celery / Auth / Docker

## 2. 核心工程点

### 2.1 Agent 工作流闭环

后端服务围绕“意图分析 → 任务拆解 → 工具执行 → 答案合成”组织，适合用于讲解应用层 Agent 的工程拆分方式：

- 意图分析和任务拆解集中在后端服务层；
- 工具调用结果会进入 trace 和 session replay；
- 前端围绕异步任务状态、工具目录、评估指标和会话回放做可视化。

### 2.2 Provider 抽象与 mock fallback

后端模型接入集中在：

- `backend/app/config.py`
- `backend/app/providers/llm.py`
- `backend/app/service.py`

公开版默认保留 mock fallback 和 OpenAI-compatible 配置能力，避免把项目绑定到单一厂商或私人调试环境。

### 2.3 运行验证链

建议按以下顺序验证：

```powershell
cd LifeHelper\backend
py -m pytest
```

```powershell
cd LifeHelper\frontend
npm.cmd install
npm.cmd run build
```

如需做本地应用级验证：

```powershell
cd LifeHelper\backend
uvicorn app.main:app --reload
```

```powershell
cd LifeHelper\frontend
npm.cmd run dev
```

可检查的路径包括：

- `GET /health`
- `GET /api/runtime`
- `GET /api/ready`
- `GET /api/tools`
- `POST /api/chat/async`
- `GET /api/tasks/{task_id}`
- `GET /api/sessions/{session_id}/replay`

## 3. UI 走查建议

本地启动前后端后，建议覆盖以下路径：

1. 打开首页，确认主面板正常渲染。
2. 检查 runtime / readiness 状态是否符合当前配置。
3. 在 Chat Request 面板输入一个简单请求并提交。
4. 等待 Response Summary 渲染。
5. 查看工具目录、Trace、任务 DAG、评估和会话回放面板。
6. 如启用手动工具运行，执行一个无外部依赖的本地工具并确认结果。

截图或 GIF 应放在仓库内的公开目录后再从 README 引用；不要引用本机 `tmp/`、绝对路径或包含私人 prompt / key / debug report 的素材。

## 4. 面试讲解边界

适合强调：

- 如何把 LLM 调用包装成可观察的后端服务；
- 如何把任务拆解、工具调度、trace、replay、evaluation 串成工程闭环；
- 如何通过 mock provider 和 OpenAI-compatible 配置降低演示门槛；
- 如何用测试、构建和 smoke check 保证 Demo 不是只在文档里存在。

不建议夸大：

- 不把当前项目描述成生产级线上系统；
- 不声称已经处理真实用户数据或真实商业流量；
- 不把可选的 Redis / PostgreSQL / Celery 路径说成必须已在线上运行；
- 不把模型训练、微调或底层 Agent 平台能力包装成项目核心。

## 5. 后续补强

如果继续把这个项目往公开作品集推进，下一步最值的是：

1. 补仓库内截图或短 GIF。
2. 跑通并记录 Docker / Redis / PostgreSQL / Celery 的 smoke check。
3. 给前端演示路径整理一条 2-3 分钟 walkthrough。
4. 增加少量 provider-backed 示例，同时保留 mock fallback 作为默认公开演示路径。
