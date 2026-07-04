# Architecture Notes

## Current MVP

The repository is organized as a small full-stack monorepo:

- `backend/`
  - `app/agent/intents.py`: request classification
  - `app/agent/tasks.py`: task graph generation
  - `app/agent/reliability.py`: retry wrapper
  - `app/agent/session.py`: memory, Redis, and PostgreSQL session persistence
  - `app/queue.py`: inline execution and Celery-compatible task queue bridge
  - `app/tasks.py`: Celery worker task entrypoint
  - `app/agent/evaluation_store.py`: JSONL or PostgreSQL evaluation history
  - `app/agent/debug_report_store.py`: JSONL or PostgreSQL debug report history
  - `app/service.py`: orchestration entrypoint
  - `app/schemas.py`: API response contracts, including evaluation summaries
  - `app/routes.py`: API entrypoints including evaluation, debug, replay, and progress snapshots
- `frontend/`
  - `src/App.tsx`: top-level experience
  - `src/hooks/useAgent.ts`: async submission and task polling
  - `src/components/`: chat, queue, result, trace, and evaluation panels

## Implemented flow

1. Receive a chat request
2. Analyze the likely intent
3. Decompose the request into task nodes
4. Execute each tool with a reliability wrapper
5. Run inline immediately or enqueue the top-level chat task for Celery
6. Record a timed trace of the workflow
7. Save session progress through the configured session store
8. Build per-response evaluation metrics, including completion, tool selection,
   retries, response time, optional human scores, and append them to recent run history
9. Return final answer plus task, trace, session, and evaluation data
10. Let the frontend poll async task state until the result is ready
11. Expose `/api/evaluations` for aggregate dashboard metrics
12. Expose session debug reports with task graph, trace replay, and errors
13. Expose structured session replay events for the execution dashboard
14. Expose session progress snapshots for the live tool/status panel
15. Expose controlled manual tool runs for tool debugging and demos
16. Expose demo readiness scoring for interview walkthrough preparation
17. Accept manual human evaluation scores and persist them with recent runs

## What is still mocked

- Calendar, note generation, and utility guidance tools use the LLM provider when configured, otherwise they fall back to deterministic structured outputs
- The calendar tool can add events, list events, check conflicts, and set reminders with in-memory state for the current backend process
- Search can use mock mode, Tavily, or SerpAPI, aggregate top result highlights, and still depends on user-provided keys for live providers
- Weather can use mock mode or an Open-Meteo style provider with geocoding and forecast endpoints
- Docker Compose now defines backend, frontend, worker, Redis, and PostgreSQL, but real infra behavior still depends on local env setup
- Frontend now supports SSE-style live streaming progress with polling fallback
- Debug reports are persisted locally as JSONL after each completed run and now include structured replay events

## Recommended next steps

- Deepen provider-backed prompts and post-processing across tools
- Validate Redis/PostgreSQL/Celery together with filled local credentials and broker settings
- Expand the live progress stream with richer step metadata beyond task timing
- Keep the persisted debug report history aligned with session and evaluation storage strategies
- Strengthen OpenAI-compatible real provider integration and failure handling
- Deepen auth beyond the current bearer-token scaffold
