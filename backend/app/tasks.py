from __future__ import annotations

import asyncio
from typing import Any

from app.config import settings
from app.queue import create_celery_app
from app.schemas import ChatRequest
from app.service import agent_service

celery_app = create_celery_app(force=True)


def _run_task(task_name: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    task_payload = payload or {}
    if task_name == "chat":
        request = ChatRequest(**task_payload)
        response = asyncio.run(agent_service.handle_chat(request))
        return response.model_dump()

    return {"task_name": task_name, "status": "completed"}


if celery_app is not None:
    @celery_app.task(name=settings.celery_task_queue)
    def run_task(task_name: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        return _run_task(task_name, payload)
else:  # pragma: no cover
    def run_task(task_name: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        return _run_task(task_name, payload)
