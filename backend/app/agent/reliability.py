from collections.abc import Awaitable, Callable

from app.agent.errors import classify_error


class ReliabilityManager:
    def __init__(self) -> None:
        self.retry_policy = {
            "web_search": 2,
            "calendar_manager": 2,
            "note_generator": 1,
            "default": 1,
        }
        self.last_retry_count = 0

    async def execute_with_retry(
        self,
        tool_name: str,
        runner: Callable[[], Awaitable[object]],
    ) -> tuple[object, int, str | None]:
        max_attempts = self.retry_policy.get(tool_name, self.retry_policy["default"])
        attempt = 0
        last_error: Exception | None = None
        self.last_retry_count = 0

        while attempt < max_attempts:
            attempt += 1
            try:
                self.last_retry_count = max(attempt - 1, 0)
                return await runner(), attempt, None
            except Exception as exc:
                last_error = exc

        if last_error is not None:
            error_category = classify_error("tool_execution_failed")
            self.last_retry_count = max(attempt - 1, 0)
            return {"error": str(last_error)}, attempt, error_category
        raise RuntimeError(f"Execution failed for {tool_name}")
