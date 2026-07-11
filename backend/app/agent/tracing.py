from datetime import datetime, timezone
from time import perf_counter

from app.schemas import TraceStep


class TraceLogger:
    def __init__(self) -> None:
        self.steps: list[TraceStep] = []

    def add(
        self,
        step: str,
        detail: str,
        status: str,
        task_id: str | None = None,
        tool: str | None = None,
        error_category: str | None = None,
        started_at: str | None = None,
        duration_ms: float = 0.0,
    ) -> None:
        self.steps.append(
            TraceStep(
                step=step,
                detail=detail,
                status=status,
                task_id=task_id,
                tool=tool,
                error_category=error_category,
                started_at=started_at,
                duration_ms=duration_ms,
            )
        )

    def export(self) -> list[TraceStep]:
        return self.steps


class TraceTimer:
    def __init__(self) -> None:
        self.started_at = datetime.now(timezone.utc).isoformat()
        self._started = perf_counter()

    def elapsed_ms(self) -> float:
        return round((perf_counter() - self._started) * 1000, 2)
