# LifeHelper Project Intake

This document records the public project boundary and next-step roadmap for `LifeHelper`.

## Project baseline

- Project name: `LifeHelper`
- Project type: full-stack AI Agent demo application
- Main purpose: local portfolio walkthrough, interview discussion, and safe engineering experimentation
- Public repository: `https://github.com/galanime/LifeHelper.git`

## Technical scope

- Frontend: React + TypeScript
- Backend: FastAPI
- UI library: Ant Design
- Optional infrastructure: Redis, PostgreSQL, Celery, Docker
- Supported local platforms: Windows and macOS

## Model and provider boundary

The backend uses an OpenAI-compatible provider abstraction so the project can run with either mock behavior or a user-provided compatible endpoint.

Public docs and examples should keep provider configuration generic:

- `OPENAI_API_KEY=`
- `OPENAI_BASE_URL=`
- `MODEL_NAME=gpt-4o-mini`
- `TAVILY_API_KEY=`
- `SERPAPI_API_KEY=`
- `DATABASE_URL=`
- `REDIS_URL=`
- `SESSION_BACKEND=`
- `CORS_ORIGINS=`
- `VITE_API_BASE=`

Real keys, local provider URLs, database passwords, Redis passwords, screenshots with private prompts, and generated debug reports should stay outside git.

## Safe demo boundary

The public version is intended to demonstrate engineering structure rather than production readiness:

- mock providers are supported for no-key demos;
- external search and weather integrations are optional;
- Redis, PostgreSQL, Celery, and bearer-token auth are optional local stack paths;
- production hardening, hosted deployment, and real user data handling are outside the current public demo scope.

## Roadmap

Near-term improvements that are safe to discuss publicly:

1. Add repository-hosted screenshots or a short walkthrough GIF.
2. Run and document the Redis / PostgreSQL / Celery stack path with a clean smoke-check transcript.
3. Improve frontend code splitting if the Ant Design bundle warning becomes relevant.
4. Add a small set of provider-backed examples while keeping mock fallback as the default public demo path.
5. Expand auth beyond the current bearer-token scaffold if the project is moved beyond local demos.
