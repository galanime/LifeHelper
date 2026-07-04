import pytest
import httpx

from app.providers.search import SearchProvider


@pytest.mark.anyio
async def test_search_provider_uses_mock_results_when_not_configured() -> None:
    provider = SearchProvider(provider="mock", base_url="")

    result = await provider.search("Shanghai weekend trip")

    assert result.source == "mock"
    assert "Mock search results" in result.answer


class FakeAsyncClient:
    def __init__(self, response_data: dict, status_code: int = 200, text: str | None = None) -> None:
        self.response_data = response_data
        self.status_code = status_code
        self.text = text
        self.calls: list[dict] = []

    async def __aenter__(self) -> "FakeAsyncClient":
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        return None

    async def request(self, method: str, url: str, headers: dict, json=None, params=None):
        self.calls.append(
            {
                "method": method,
                "url": url,
                "headers": headers,
                "json": json,
                "params": params,
            }
        )

        request = httpx.Request(method, url)
        if self.text is not None:
            return httpx.Response(self.status_code, text=self.text, request=request)
        return httpx.Response(self.status_code, json=self.response_data, request=request)


@pytest.mark.anyio
async def test_search_provider_builds_tavily_request(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_client = FakeAsyncClient(
        {
            "answer": "Bund skyline and food guide",
            "results": [
                {
                    "title": "Bund guide",
                    "content": "Start with the Bund skyline before dinner.",
                    "url": "https://example.com/bund",
                }
            ],
        }
    )

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda timeout=30.0: fake_client,
    )

    provider = SearchProvider(
        provider="tavily",
        base_url="https://api.tavily.com",
        tavily_api_key="test-key",
    )

    result = await provider.search("Shanghai weekend trip")

    assert result.source == "tavily"
    assert "Bund skyline and food guide" in result.answer
    assert "Sources:" in result.answer
    assert "Bund guide" in result.answer
    assert "https://example.com/bund" in result.answer
    assert fake_client.calls == [
        {
            "method": "POST",
            "url": "https://api.tavily.com/search",
            "headers": {"Content-Type": "application/json"},
            "json": {
                "query": "Shanghai weekend trip",
                "api_key": "test-key",
                "search_depth": "basic",
                "include_answer": True,
                "include_raw_content": False,
                "max_results": 5,
            },
            "params": None,
        }
    ]


@pytest.mark.anyio
async def test_search_provider_builds_serpapi_request(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_client = FakeAsyncClient(
        {
            "organic_results": [
                {
                    "title": "48 hours in Shanghai",
                    "snippet": "Start at the Bund, then Yu Garden and Xintiandi.",
                    "link": "https://example.com/shanghai-48h",
                },
                {
                    "title": "Shanghai food walk",
                    "snippet": "Add coffee and local noodles between sightseeing stops.",
                    "link": "https://example.com/food-walk",
                }
            ]
        }
    )

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda timeout=30.0: fake_client,
    )

    provider = SearchProvider(
        provider="serpapi",
        base_url="https://serpapi.com",
        serpapi_api_key="test-key",
    )

    result = await provider.search("Shanghai weekend trip")

    assert result.source == "serpapi"
    assert result.answer.startswith("Search highlights for: Shanghai weekend trip")
    assert "48 hours in Shanghai" in result.answer
    assert "Shanghai food walk" in result.answer
    assert fake_client.calls == [
        {
            "method": "GET",
            "url": "https://serpapi.com/search",
            "headers": {"Content-Type": "application/json"},
            "json": None,
            "params": {
                "engine": "google",
                "q": "Shanghai weekend trip",
                "api_key": "test-key",
            },
        }
    ]


@pytest.mark.anyio
async def test_search_provider_falls_back_on_http_error(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_client = FakeAsyncClient({"error": "bad key"}, status_code=401)

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda timeout=30.0: fake_client,
    )

    provider = SearchProvider(
        provider="tavily",
        base_url="https://api.tavily.com",
        tavily_api_key="bad-key",
    )

    result = await provider.search("Shanghai weekend trip")

    assert result.source == "tavily:fallback"
    assert "Mock search results for: Shanghai weekend trip" in result.answer
    assert "HTTP 401" in result.answer


@pytest.mark.anyio
async def test_search_provider_falls_back_on_invalid_json(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_client = FakeAsyncClient({}, text="not-json")

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda timeout=30.0: fake_client,
    )

    provider = SearchProvider(
        provider="serpapi",
        base_url="https://serpapi.com",
        serpapi_api_key="test-key",
    )

    result = await provider.search("Shanghai weekend trip")

    assert result.source == "serpapi:fallback"
    assert "JSONDecodeError" in result.answer


@pytest.mark.anyio
async def test_search_provider_returns_generic_answer_for_empty_payload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_client = FakeAsyncClient({})

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda timeout=30.0: fake_client,
    )

    provider = SearchProvider(
        provider="tavily",
        base_url="https://api.tavily.com",
        tavily_api_key="test-key",
    )

    result = await provider.search("Shanghai weekend trip")

    assert result.source == "tavily"
    assert result.answer == "Search results for: Shanghai weekend trip"


def test_search_provider_deduplicates_and_limits_highlights() -> None:
    provider = SearchProvider(provider="tavily", base_url="", tavily_api_key="")

    highlights = provider._extract_result_highlights(
        [
            {"title": "A", "content": "First", "url": "https://example.com/a"},
            {"title": "Duplicate", "content": "Same link", "url": "https://example.com/a"},
            {"title": "B", "content": "Second", "url": "https://example.com/b"},
            {"title": "C", "content": "Third", "url": "https://example.com/c"},
            {"title": "D", "content": "Fourth", "url": "https://example.com/d"},
        ]
    )

    assert "A: First" in highlights
    assert "Duplicate" not in highlights
    assert "D: Fourth" not in highlights
    assert highlights.count("\n") == 2
