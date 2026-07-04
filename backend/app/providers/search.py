from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx

from app.config import settings


@dataclass
class SearchResult:
    query: str
    answer: str
    source: str


class SearchProvider:
    def __init__(
        self,
        provider: str | None = None,
        base_url: str | None = None,
        tavily_api_key: str | None = None,
        serpapi_api_key: str | None = None,
    ) -> None:
        self.provider = provider or settings.search_provider
        self.base_url = base_url or settings.search_base_url
        self.tavily_api_key = tavily_api_key or settings.tavily_api_key
        self.serpapi_api_key = serpapi_api_key or settings.serpapi_api_key

    def is_configured(self) -> bool:
        if self.provider == "tavily":
            return bool(self.base_url and self.tavily_api_key)
        if self.provider == "serpapi":
            return bool(self.base_url and self.serpapi_api_key)
        return False

    async def search(self, query: str) -> SearchResult:
        if not self.is_configured():
            return self._fallback_result(query)

        request = self._build_request(query)

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.request(
                    method=request["method"],
                    url=request["url"],
                    headers=request["headers"],
                    json=request.get("json"),
                    params=request.get("params"),
                )
                response.raise_for_status()
                data = response.json()
        except httpx.HTTPStatusError as exc:
            return self._fallback_result(
                query,
                f"{self.provider} search returned HTTP {exc.response.status_code}.",
            )
        except (httpx.HTTPError, ValueError) as exc:
            return self._fallback_result(
                query,
                f"{self.provider} search fallback: {exc.__class__.__name__}.",
            )

        answer = self._extract_answer(data, query)
        return SearchResult(query=query, answer=answer, source=self.provider)

    def _fallback_result(self, query: str, reason: str | None = None) -> SearchResult:
        answer = f"Mock search results for: {query}"
        if reason:
            answer = f"{answer} ({reason})"
        source = "mock" if not self.is_configured() else f"{self.provider}:fallback"
        return SearchResult(query=query, answer=answer, source=source)

    def _build_request(self, query: str) -> dict[str, Any]:
        base_url = self.base_url.rstrip("/")

        if self.provider == "tavily":
            return {
                "method": "POST",
                "url": f"{base_url}/search",
                "headers": {"Content-Type": "application/json"},
                "json": {
                    "query": query,
                    "api_key": self.tavily_api_key,
                    "search_depth": "basic",
                    "include_answer": True,
                    "include_raw_content": False,
                    "max_results": 5,
                },
            }

        if self.provider == "serpapi":
            return {
                "method": "GET",
                "url": f"{base_url}/search",
                "headers": {"Content-Type": "application/json"},
                "params": {
                    "engine": "google",
                    "q": query,
                    "api_key": self.serpapi_api_key,
                },
            }

        raise ValueError(f"Unsupported search provider: {self.provider}")

    def _extract_answer(self, data: object, query: str) -> str:
        if isinstance(data, dict):
            if self.provider == "tavily":
                answer = data.get("answer")
                if isinstance(answer, str) and answer.strip():
                    highlights = self._extract_result_highlights(data.get("results"))
                    if highlights:
                        return f"{answer}\nSources:\n{highlights}"
                    return answer

            if self.provider == "serpapi":
                answer_box = data.get("answer_box")
                if isinstance(answer_box, dict):
                    for key in ("answer", "snippet", "title"):
                        value = answer_box.get(key)
                        if isinstance(value, str) and value.strip():
                            highlights = self._extract_result_highlights(data.get("organic_results"))
                            if highlights:
                                return f"{value}\nSources:\n{highlights}"
                            return value

                organic_results = data.get("organic_results")
                highlights = self._extract_result_highlights(organic_results)
                if highlights:
                    return f"Search highlights for: {query}\n{highlights}"

            for key in ("answer", "summary", "content", "result"):
                value = data.get(key)
                if isinstance(value, str) and value.strip():
                    return value
            highlights = self._extract_result_highlights(data.get("results"))
            if highlights:
                return f"Search highlights for: {query}\n{highlights}"

        return f"Search results for: {query}"

    def _extract_result_highlights(self, results: object, limit: int = 3) -> str:
        if not isinstance(results, list):
            return ""

        highlights: list[str] = []
        seen: set[str] = set()
        for item in results:
            if not isinstance(item, dict):
                continue

            title = self._clean_text(item.get("title"))
            snippet = self._clean_text(item.get("content") or item.get("snippet") or item.get("description"))
            link = self._clean_text(item.get("url") or item.get("link"))
            dedupe_key = link or title or snippet
            if not dedupe_key or dedupe_key in seen:
                continue
            seen.add(dedupe_key)

            summary = snippet or title or link
            source = f" ({link})" if link else ""
            label = title if title and title != summary else "Result"
            highlights.append(f"- {label}: {summary}{source}")
            if len(highlights) >= limit:
                break

        return "\n".join(highlights)

    def _clean_text(self, value: object) -> str:
        if not isinstance(value, str):
            return ""
        return " ".join(value.split())
