import httpx
from urllib.parse import urlsplit

from app.config import settings


def _clean_lines(content: str) -> list[str]:
    return [line.strip(" \t\r-*") for line in content.splitlines() if line.strip()]


def _format_bullets(lines: list[str]) -> str:
    return "\n".join(f"- {line}" for line in lines)


class LLMProvider:
    def __init__(self) -> None:
        self.model_name = settings.model_name
        self.base_url = settings.openai_base_url
        self.api_key = settings.openai_api_key

    def is_configured(self) -> bool:
        return bool(self.api_key and self.base_url)

    async def summarize(self, prompt: str) -> str:
        if not self.is_configured():
            return f"Mock LLM summary for: {prompt[:120]}"

        return await self._chat_completion(
            "You are a concise assistant that creates structured summaries.",
            prompt,
            fallback=f"Provider-backed summary using {self.model_name}: {prompt[:120]}",
        )

    async def generate_plan(self, goal: str, context: str) -> str:
        if not self.is_configured():
            return (
                "Suggested schedule:\n"
                "- 09:00 - Kickoff and confirm priorities\n"
                "- 11:00 - Deep work block for the primary objective\n"
                "- 14:00 - Review findings and adjust the plan\n"
                "- 17:30 - Wrap up with a concise summary and next actions\n"
                "Planning notes:\n"
                f"- Goal: {goal[:120]}\n"
                f"- Context: {context[:180]}"
            )

        prompt = (
            f"Goal: {goal}\n"
            f"Context: {context}\n\n"
            "Create a concise but practical day plan with 3-5 time blocks and short planning notes."
        )
        content = await self._chat_completion(
            "You are a planning assistant that writes structured schedules.",
            prompt,
            fallback=f"Structured plan for {goal[:120]}",
        )
        return self._normalize_plan(content, goal, context)

    async def generate_notes(self, content: str) -> str:
        if not self.is_configured():
            return (
                "Structured notes:\n"
                f"- Summary: Mock LLM summary for: {content[:120]}\n"
                f"- Key point 1: {content[:80] or 'Clarify the user goal.'}\n"
                "- Key point 2: Convert the strongest signal into a final answer.\n"
                "- Recommended next step: prepare the final user-facing response."
            )

        prompt = (
            f"Source content:\n{content}\n\n"
            "Write structured notes with a summary, two key points, and a recommended next step."
        )
        content = await self._chat_completion(
            "You are a writing assistant that produces structured notes.",
            prompt,
            fallback=f"Structured notes for {content[:120]}",
        )
        return self._normalize_notes(content)

    async def generate_tool_guidance(
        self,
        tool_label: str,
        request: str,
        focus_points: list[str],
        fallback: str,
    ) -> str:
        if not self.is_configured():
            return fallback

        prompt = (
            f"Tool: {tool_label}\n"
            f"User request: {request}\n"
            f"Focus points:\n{_format_bullets(focus_points)}\n\n"
            "Write concise, structured guidance. Keep clear bullets and include practical caveats."
        )
        content = await self._chat_completion(
            "You are a specialized LifeHelper tool that returns grounded, user-facing guidance.",
            prompt,
            fallback=fallback,
        )
        return self._normalize_tool_guidance(tool_label, request, content)

    async def _chat_completion(self, system_prompt: str, user_prompt: str, fallback: str) -> str:
        endpoint = self._build_endpoint()
        payload = {
            "model": self.model_name,
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": user_prompt,
                },
            ],
            "temperature": 0.3,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(endpoint, json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()
        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code
            return f"{fallback} (LLM provider returned HTTP {status_code}.)"
        except (httpx.HTTPError, ValueError) as exc:
            return f"{fallback} (LLM provider fallback: {exc.__class__.__name__}.)"

        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            return f"{fallback} (LLM provider returned no choices.)"

        first_choice = choices[0]
        if not isinstance(first_choice, dict):
            return f"{fallback} (LLM provider returned malformed choices.)"

        message = first_choice.get("message", {})
        if not isinstance(message, dict):
            return f"{fallback} (LLM provider returned malformed message.)"

        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            return f"{fallback} (LLM provider returned empty content.)"

        return content

    def _build_endpoint(self) -> str:
        base_url = self.base_url.strip().rstrip("/")
        if base_url.endswith("/chat/completions"):
            return base_url

        path = urlsplit(base_url).path.rstrip("/")
        if not path:
            return f"{base_url}/v1/chat/completions"
        if path.endswith("/v1"):
            return f"{base_url}/chat/completions"
        return f"{base_url}/chat/completions"

    def _normalize_plan(self, content: str, goal: str, context: str) -> str:
        if "Suggested schedule:" in content and "Planning notes:" in content:
            return content.strip()

        lines = _clean_lines(content)
        schedule_lines = [
            line for line in lines if any(char.isdigit() for char in line) and (":" in line or "-" in line)
        ][:5]
        if not schedule_lines:
            schedule_lines = [
                "09:00 - Confirm priorities and success criteria",
                "11:00 - Work through the most important task",
                "14:00 - Review progress and resolve open questions",
                "17:30 - Summarize outcomes and next actions",
            ]

        note_candidates = [line for line in lines if line not in schedule_lines]
        notes = note_candidates[:3] or [
            f"Goal: {goal[:120]}",
            f"Context: {context[:180]}",
        ]

        return (
            "Suggested schedule:\n"
            f"{_format_bullets(schedule_lines)}\n"
            "Planning notes:\n"
            f"{_format_bullets(notes)}"
        )

    def _normalize_notes(self, content: str) -> str:
        if (
            "Structured notes:" in content
            and "Summary:" in content
            and "Recommended next step:" in content
        ):
            return content.strip()

        lines = _clean_lines(content)
        summary = lines[0] if lines else "No summary was provided."
        key_points = lines[1:3]
        while len(key_points) < 2:
            key_points.append("Clarify the most important next action.")
        next_step = lines[3] if len(lines) > 3 else "Prepare a concise user-facing response."

        return (
            "Structured notes:\n"
            f"- Summary: {summary}\n"
            f"- Key point 1: {key_points[0]}\n"
            f"- Key point 2: {key_points[1]}\n"
            f"- Recommended next step: {next_step}"
        )

    def _normalize_tool_guidance(self, tool_label: str, request: str, content: str) -> str:
        if tool_label in content and "-" in content:
            return content.strip()

        lines = _clean_lines(content)
        while len(lines) < 3:
            lines.append("Add one concrete next step before acting.")

        return (
            f"{tool_label}:\n"
            f"- Context: {request[:160] or 'the user request'}\n"
            f"{_format_bullets(lines[:4])}"
        )

    async def compose_final_answer(self, intent: str, original_message: str, context: str) -> str:
        prompt = (
            f"Intent: {intent}\n"
            f"User request: {original_message}\n"
            f"Tool context:\n{context}\n\n"
            "Write a concise, structured final answer for the user."
        )
        return await self.summarize(prompt)
