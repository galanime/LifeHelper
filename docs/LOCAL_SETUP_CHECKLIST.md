# Local Setup Checklist

This file is for local completion only.
Do not put real secrets into tracked files. Fill real values in:

- `backend/.env.local`
- `frontend/.env.local`

## 1. Core backend

Required for real model calls:

```env
OPENAI_API_KEY=
OPENAI_BASE_URL=
MODEL_NAME=gpt-4o-mini
```

Please fill:

- `OPENAI_API_KEY`: your real API key
- `OPENAI_BASE_URL`: OpenAI-compatible endpoint base URL for your local or deployed model provider
- `MODEL_NAME`: model id you want this project to use, such as `gpt-4o-mini` or another model supported by your provider

## 2. Search provider

Optional unless you want real web search:

```env
SEARCH_PROVIDER=mock
SEARCH_BASE_URL=
TAVILY_API_KEY=
SERPAPI_API_KEY=
```

Please choose one:

- `SEARCH_PROVIDER=mock`: no extra config needed
- `SEARCH_PROVIDER=tavily`: set `SEARCH_BASE_URL=https://api.tavily.com` and fill `TAVILY_API_KEY`
- `SEARCH_PROVIDER=serpapi`: set `SEARCH_BASE_URL=https://serpapi.com` and fill `SERPAPI_API_KEY`

## 3. Session persistence

Optional unless you want Redis/PostgreSQL-backed sessions:

```env
SESSION_BACKEND=memory
REDIS_URL=
DATABASE_URL=
```

Please choose one:

- `SESSION_BACKEND=memory`: no extra infra needed
- `SESSION_BACKEND=redis`: fill `REDIS_URL`
- `SESSION_BACKEND=postgres`: fill `DATABASE_URL`

## 4. Async task queue

Required only if you want real Celery async execution:

```env
USE_CELERY=false
CELERY_BROKER_URL=
CELERY_RESULT_BACKEND=
CELERY_TASK_QUEUE=app.tasks.run_task
```

Please fill:

- `USE_CELERY=true` to enable worker mode
- `CELERY_BROKER_URL`: usually Redis URL
- `CELERY_RESULT_BACKEND`: usually same Redis URL
- `CELERY_TASK_QUEUE`: keep default unless we later rename the task

Worker start command:

```powershell
cd backend
celery -A app.tasks worker --loglevel=info
```

Shortcut script:

```powershell
cd <repo-root>
.\scripts\dev-up.ps1 -WithWorker
```

## 5. API auth

Optional unless you want protected APIs:

```env
ENABLE_AUTH=false
API_BEARER_TOKEN=
VITE_API_BEARER_TOKEN=
```

Please fill:

- `ENABLE_AUTH=true` to require bearer token
- `API_BEARER_TOKEN`: the token frontend or API clients will send
- `VITE_API_BEARER_TOKEN`: same token for the local frontend build

## 6. Frontend

Frontend local file:

```env
VITE_API_BASE=http://127.0.0.1:8000/api
VITE_API_BEARER_TOKEN=
```

Please fill:

- `VITE_API_BASE`: backend API base URL for your local or deployed environment
- `VITE_API_BEARER_TOKEN`: required only when `ENABLE_AUTH=true`

## 7. Quick start paths

Local dev:

```powershell
cd <repo-root>
.\scripts\dev-up.ps1
```

Docker full stack:

```powershell
Copy-Item backend/.env.stack.example backend/.env
Copy-Item frontend/.env.example frontend/.env
cd <repo-root>
.\scripts\docker-up.ps1
```

Docker status and logs:

```powershell
cd <repo-root>
.\scripts\docker-status.ps1
.\scripts\docker-logs.ps1
.\scripts\docker-down.ps1
```

Smoke check:

```powershell
cd <repo-root>
.\scripts\smoke-check.ps1
```

With auth enabled:

```powershell
cd <repo-root>
.\scripts\smoke-check.ps1 -BearerToken "<your-token>"
```

With a custom session/message:

```powershell
cd <repo-root>
.\scripts\smoke-check.ps1 -SessionId "demo-check" -Message "Please verify the async pipeline and summarize the result."
```

It verifies:

- backend health
- runtime readiness
- readiness endpoint
- tool catalog
- async task submission and polling
- frontend page reachability

If Docker is unavailable, use:

```powershell
cd <repo-root>
.\scripts\dev-up.ps1
.\scripts\dev-up.ps1 -WithWorker
```

## 8. What I need from you next

To continue real integration work efficiently, the most useful info is:

1. Whether you want me to wire real `OpenAI-compatible` calls now.
2. Whether async queue should use `Redis + Celery` right away.
3. Which search provider you prefer first: `mock`, `tavily`, or `serpapi`.
4. Whether session persistence should land on `memory`, `redis`, or `postgres` first.
