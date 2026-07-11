# LifeHelper 本地运行手册

## 环境

- Windows PowerShell
- Python 3.13：使用 `py -3`
- Node.js/npm：PowerShell 中使用 `npm.cmd`

## 后端

```powershell
cd D:\C0dex-AIcoding\LifeHelper\backend
py -3 -m pip install -r requirements.txt
py -3 -m pytest -q
py -3 -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

健康检查：`http://127.0.0.1:8000/health`。

## 前端

```powershell
cd D:\C0dex-AIcoding\LifeHelper\frontend
npm.cmd install
npm.cmd run build
npm.cmd run dev -- --host 127.0.0.1 --port 5173
```

应用：`http://127.0.0.1:5173/`。

## 快速验证

1. 确认顶部 Runtime 为 mock/inline/local-safe 状态。
2. 从场景模板启动一次请求。
3. 等待任务完成，检查 DAG 节点、Trace、答案和 Evaluation。
4. 加载 Replay，拖动时间轴并检查 Inspector 联动。
5. 运行一个不依赖外部服务的工具。
6. 打开当前会话回放与调试报告；对外展示前确认不含凭据值、私人路径或真实用户数据。

## 常见问题

- `python` 指向 WindowsApps：改用 `py -3`。
- 端口占用：用 `netstat -ano | Select-String ':8000|:5173'` 定位，不盲目终止无关进程。
- 外部 Provider 不可用：保持 mock 模式；公开 Demo 不依赖真实密钥。
- 前端显示旧内容：确认 Vite dev server，或重新构建并刷新浏览器。
