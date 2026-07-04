import pytest
import httpx

from app.providers.llm import LLMProvider


@pytest.mark.anyio
async def test_llm_provider_uses_mock_summary_when_not_configured() -> None:
    provider = LLMProvider()
    provider.api_key = ""
    provider.base_url = ""

    result = await provider.summarize("test prompt")

    assert "Mock LLM summary" in result


@pytest.mark.anyio
async def test_llm_provider_composes_final_answer_with_fallback() -> None:
    provider = LLMProvider()
    provider.api_key = ""
    provider.base_url = ""

    result = await provider.compose_final_answer(
        "planning",
        "Please plan a Shanghai day trip",
        "task-search: sights\ntask-plan: timeline",
    )

    assert "Mock LLM summary" in result


@pytest.mark.anyio
async def test_llm_provider_generates_plan_with_fallback() -> None:
    provider = LLMProvider()
    provider.api_key = ""
    provider.base_url = ""

    result = await provider.generate_plan("draft_plan", "Bund skyline and food stops")

    assert "Suggested schedule:" in result
    assert "Planning notes:" in result


@pytest.mark.anyio
async def test_llm_provider_generates_notes_with_fallback() -> None:
    provider = LLMProvider()
    provider.api_key = ""
    provider.base_url = ""

    result = await provider.generate_notes("Collect planning context and summarize the trip.")

    assert "Structured notes:" in result
    assert "Recommended next step:" in result


def test_llm_provider_normalizes_unstructured_plan() -> None:
    provider = LLMProvider()

    result = provider._normalize_plan(
        "Start at 10:00 with research\nThen 13:30 - draft the answer\nClose with review",
        "prepare launch plan",
        "user needs a practical schedule",
    )

    assert result.startswith("Suggested schedule:")
    assert "- Start at 10:00 with research" in result
    assert "- Then 13:30 - draft the answer" in result
    assert "Planning notes:" in result
    assert "- Close with review" in result


def test_llm_provider_adds_default_schedule_when_plan_has_no_times() -> None:
    provider = LLMProvider()

    result = provider._normalize_plan(
        "Prioritize the project, review risks, and prepare the handoff.",
        "prepare launch plan",
        "release work",
    )

    assert "Suggested schedule:" in result
    assert "- 09:00 - Confirm priorities and success criteria" in result
    assert "Planning notes:" in result
    assert "- Prioritize the project, review risks, and prepare the handoff." in result


def test_llm_provider_preserves_structured_plan() -> None:
    provider = LLMProvider()
    content = "Suggested schedule:\n- 09:00 - Start\nPlanning notes:\n- Keep it focused"

    result = provider._normalize_plan(content, "goal", "context")

    assert result == content


def test_llm_provider_normalizes_unstructured_notes() -> None:
    provider = LLMProvider()

    result = provider._normalize_notes(
        "The trip needs a compact plan.\nBook the museum first.\nLeave dinner flexible.\nConfirm transit."
    )

    assert result.startswith("Structured notes:")
    assert "- Summary: The trip needs a compact plan." in result
    assert "- Key point 1: Book the museum first." in result
    assert "- Key point 2: Leave dinner flexible." in result
    assert "- Recommended next step: Confirm transit." in result


def test_llm_provider_preserves_structured_notes() -> None:
    provider = LLMProvider()
    content = (
        "Structured notes:\n"
        "- Summary: Existing summary\n"
        "- Key point 1: Existing point\n"
        "- Recommended next step: Existing step"
    )

    result = provider._normalize_notes(content)

    assert result == content


def test_llm_provider_normalizes_unstructured_tool_guidance() -> None:
    provider = LLMProvider()

    result = provider._normalize_tool_guidance(
        "Route guidance",
        "Bund to Xintiandi",
        "Use metro first\nWalk the last leg\nKeep ride-hailing as backup",
    )

    assert result.startswith("Route guidance:")
    assert "- Context: Bund to Xintiandi" in result
    assert "- Use metro first" in result
    assert "- Keep ride-hailing as backup" in result


def _mock_async_client(handler):
    original_client = httpx.AsyncClient

    def factory(*args, **kwargs):
        return original_client(transport=httpx.MockTransport(handler))

    return factory


def test_llm_provider_builds_v1_endpoint_from_root_base_url() -> None:
    provider = LLMProvider()
    provider.base_url = "https://llm.example"

    assert provider._build_endpoint() == "https://llm.example/v1/chat/completions"


def test_llm_provider_preserves_existing_api_root_in_base_url() -> None:
    provider = LLMProvider()
    provider.base_url = "https://llm.example/v1beta/openai"

    assert provider._build_endpoint() == "https://llm.example/v1beta/openai/chat/completions"


@pytest.mark.anyio
async def test_llm_provider_returns_provider_content(monkeypatch: pytest.MonkeyPatch) -> None:
    provider = LLMProvider()
    provider.api_key = "test-key"
    provider.base_url = "https://llm.example"

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == "https://llm.example/v1/chat/completions"
        assert request.headers["authorization"] == "Bearer test-key"
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "Provider response"}}]},
        )

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        _mock_async_client(handler),
    )

    result = await provider._chat_completion("system", "user", "fallback")

    assert result == "Provider response"


@pytest.mark.anyio
async def test_llm_provider_generates_provider_tool_guidance(monkeypatch: pytest.MonkeyPatch) -> None:
    provider = LLMProvider()
    provider.api_key = "test-key"
    provider.base_url = "https://llm.example"

    def handler(request: httpx.Request) -> httpx.Response:
        payload = request.read().decode()
        assert "Weather guidance" in payload
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": "Weather guidance:\n- Bring a light jacket\n- Keep an indoor backup"
                        }
                    }
                ]
            },
        )

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        _mock_async_client(handler),
    )

    result = await provider.generate_tool_guidance(
        "Weather guidance",
        "Shanghai weekend",
        ["packing", "backup plan"],
        "fallback weather",
    )

    assert "Weather guidance:" in result
    assert "Bring a light jacket" in result


@pytest.mark.anyio
async def test_llm_provider_falls_back_on_http_error(monkeypatch: pytest.MonkeyPatch) -> None:
    provider = LLMProvider()
    provider.api_key = "test-key"
    provider.base_url = "https://llm.example"

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": "bad token"})

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        _mock_async_client(handler),
    )

    result = await provider._chat_completion("system", "user", "fallback")

    assert result == "fallback (LLM provider returned HTTP 401.)"


@pytest.mark.anyio
async def test_llm_provider_falls_back_on_empty_choices(monkeypatch: pytest.MonkeyPatch) -> None:
    provider = LLMProvider()
    provider.api_key = "test-key"
    provider.base_url = "https://llm.example"

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": []})

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        _mock_async_client(handler),
    )

    result = await provider._chat_completion("system", "user", "fallback")

    assert result == "fallback (LLM provider returned no choices.)"
