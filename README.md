# LifeHelper

LifeHelper is a full-stack AI Agent demo application for local portfolio and interview walkthroughs. It shows how LLM calls, tool execution, async task state, trace data, and evaluation metrics can be organized into a runnable product-style prototype instead of a one-off prompt demo.

## Portfolio summary

| Area | Implementation |
| --- | --- |
| Agent workflow | Intent analysis, task decomposition, ordered tool execution, retry handling, and answer synthesis |
| Tool use | Search, notes, calendar, weather, route planning, food recommendation, deal finding, and image inspection flows |
| Reliability | Mock fallback, provider readiness checks, retry wrappers, error categorization, and session snapshots |
| Observability | Timed traces, task DAG, session replay, debug report export, evaluation dashboard, and latency / retry metrics |
| Full-stack delivery | FastAPI backend, React + TypeScript frontend, optional Redis / PostgreSQL / Celery stack, Docker helpers |

## Repository layout

```text
LifeHelper/
├── backend/          # FastAPI backend, agent orchestration, tools, auth, persistence, tests
├── frontend/         # React + TypeScript demo UI
├── docs/             # Architecture notes and project context
├── scripts/          # Windows local / Docker helper scripts
└── docker-compose.yml
```

## Architecture and walkthrough

- [Architecture notes](docs/architecture.md): backend / frontend / storage boundaries and next-step roadmap.
- [Showcase notes](docs/showcase_zh.md): local verification checklist and interview-friendly demo path.

## Current capabilities

### Backend

- Intent analysis and task decomposition
- Ordered task scheduling and tool execution
- Retry wrappers and error categorization
- OpenAI-compatible provider path with mock fallback
- Search, planning, note generation, calendar, weather, route, food, deal, and image-inspection tools
- Runtime readiness reporting for LLM, search, weather, session, queue, and auth
- Memory, Redis, and PostgreSQL session persistence options
- JSONL or PostgreSQL evaluation history
- Session progress snapshots and SSE stream endpoints
- Human rating endpoint and evaluation aggregation
- Session replay endpoint for intent, task graph, tool calls, and answer synthesis
- Controlled manual tool-run endpoint for demos and tool debugging

### Frontend

- Chat input panel and async queue status polling
- Result summary panel and tool catalog panel
- Runtime configuration status panel
- Trace and task DAG visualization
- Session history and replay timeline
- Evaluation dashboard for completion, retry, latency, and manual rating metrics
- Markdown debug report download
- Live progress stream with polling fallback
- Manual tool runner and Calendar quick-action panel
- Demo readiness map for interview walkthroughs

## Verification status

Last local verification in this workspace:

```powershell
cd backend
py -m pytest
# 105 passed
```

```powershell
cd frontend
npm.cmd install
npm.cmd run build
# build passed, 0 vulnerabilities
```

The production build currently emits a large chunk warning from Ant Design, but it does not block the build.

## Run locally

### Backend

```powershell
cd backend
Copy-Item .env.example .env
Copy-Item .env.local.example .env.local
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Backend URL: `http://127.0.0.1:8000`

Optional Celery worker:

```powershell
cd backend
celery -A app.tasks worker --loglevel=info
```

Enable async queue mode by setting:

```env
USE_CELERY=true
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
CELERY_TASK_QUEUE=app.tasks.run_task
```

### Frontend

```powershell
cd frontend
Copy-Item .env.example .env
npm.cmd install
npm.cmd run dev
```

Frontend URL: `http://127.0.0.1:5173`

The UI submits requests through `/api/chat/async`. When Celery is disabled, requests complete inline and still flow through the same async task UI. When Celery is enabled, the frontend polls `/api/tasks/{task_id}` and listens to `/api/sessions/{session_id}/progress/stream` for live progress updates with polling fallback.

## Docker Compose

Prepare local env files:

```powershell
Copy-Item backend/.env.stack.example backend/.env
Copy-Item frontend/.env.example frontend/.env
```

Run the Redis + PostgreSQL + Celery local stack:

```powershell
docker compose up --build
```

Or use the helper scripts:

```powershell
.\scripts\docker-up.ps1
.\scripts\docker-status.ps1
.\scripts\docker-logs.ps1
.\scripts\docker-down.ps1
```

After the stack is up, run a smoke check:

```powershell
.\scripts\smoke-check.ps1
```

If Windows PowerShell blocks local scripts:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\smoke-check.ps1
```

When `ENABLE_AUTH=true`, pass the bearer token:

```powershell
.\scripts\smoke-check.ps1 -BearerToken "<your-token>"
```

The smoke check covers backend health, runtime status, readiness status, tool catalog, async chat submission, task polling, session replay, manual tool runner, and the frontend root page.

## Environment variables

Backend:

```env
OPENAI_API_KEY=
OPENAI_BASE_URL=
MODEL_NAME=gpt-4o-mini
TAVILY_API_KEY=
SERPAPI_API_KEY=
SEARCH_PROVIDER=mock
SEARCH_BASE_URL=
WEATHER_PROVIDER=mock
WEATHER_BASE_URL=
WEATHER_GEOCODING_URL=
MAP_PROVIDER=mock
AMAP_API_KEY=
AMAP_BASE_URL=https://restapi.amap.com
BAIDU_MAP_API_KEY=
BAIDU_MAP_BASE_URL=https://api.map.baidu.com
DATABASE_URL=
REDIS_URL=
SESSION_BACKEND=memory
CORS_ORIGINS=http://127.0.0.1:5173,http://localhost:5173
USE_CELERY=false
CELERY_BROKER_URL=
CELERY_RESULT_BACKEND=
CELERY_TASK_QUEUE=app.tasks.run_task
ENABLE_AUTH=false
API_BEARER_TOKEN=
EVALUATION_STORE_BACKEND=jsonl
EVALUATION_STORE_PATH=
DEBUG_REPORT_STORE_BACKEND=jsonl
DEBUG_REPORT_STORE_PATH=
```

Frontend:

```env
VITE_API_BASE=http://127.0.0.1:8000/api
VITE_API_BEARER_TOKEN=
```

Keep real secrets only in local `.env.local` files. Do not commit real provider keys.

Search provider modes:

- `SEARCH_PROVIDER=mock`: no remote search call
- `SEARCH_PROVIDER=tavily`: set `SEARCH_BASE_URL` and `TAVILY_API_KEY`
- `SEARCH_PROVIDER=serpapi`: set `SEARCH_BASE_URL` and `SERPAPI_API_KEY`

Weather provider modes:

- `WEATHER_PROVIDER=mock`: no remote weather call
- `WEATHER_PROVIDER=open-meteo`: set `WEATHER_BASE_URL` and `WEATHER_GEOCODING_URL`

Map provider modes:

- `MAP_PROVIDER=mock`: no remote map call
- `MAP_PROVIDER=amap`: set `AMAP_API_KEY`; route and POI tools call AMap Web Service APIs
- `MAP_PROVIDER=baidu`: set `BAIDU_MAP_API_KEY`; route and POI tools call Baidu Map Web Service APIs

Evaluation history defaults to local JSONL at `backend/data/evaluations.jsonl`. The `backend/data/` directory is ignored by git. For multi-instance deployments, set `EVALUATION_STORE_BACKEND=postgres` with `DATABASE_URL`; if PostgreSQL is unavailable, the backend falls back to JSONL.

Debug reports default to `backend/data/debug_reports.jsonl`; set `DEBUG_REPORT_STORE_BACKEND=postgres` with `DATABASE_URL` for multi-instance deployments.

## API surface for demos

- `GET /health`
- `GET /api/runtime`
- `GET /api/ready`
- `GET /api/tools`
- `POST /api/chat/async`
- `GET /api/tasks/{task_id}`
- `GET /api/sessions/{session_id}/progress/stream`
- `GET /api/sessions/{session_id}/replay`
- `POST /api/tools/run`

## Public-release notes

This repository is safe to demo with mock providers. Before publishing or sharing a fork, check that:

- real `.env` / `.env.local` files are not committed;
- `backend/data/` local JSONL stores are not committed;
- screenshots or debug reports do not include private prompts, contacts, or provider keys;
- production provider credentials are configured only through local environment variables or deployment secrets.

## Next steps

- Add demo screenshots or a short walkthrough GIF
- Add frontend code splitting if the Ant Design bundle warning becomes important
- Extend provider-backed prompts and post-processing across more tools
- Improve auth beyond the current bearer-token scaffold
