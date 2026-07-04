import pytest
import httpx

from app.providers.weather import WeatherProvider


class FakeAsyncClient:
    def __init__(self, responses: list[dict], status_code: int = 200) -> None:
        self.responses = responses
        self.status_code = status_code
        self.calls: list[dict] = []

    async def __aenter__(self) -> "FakeAsyncClient":
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        return None

    async def get(self, url: str, params: dict):
        self.calls.append({"url": url, "params": params})
        request = httpx.Request("GET", url)
        payload = self.responses.pop(0)
        return httpx.Response(self.status_code, json=payload, request=request)


@pytest.mark.anyio
async def test_weather_provider_uses_mock_when_not_configured() -> None:
    provider = WeatherProvider(provider="mock", base_url="", geocoding_url="")

    result = await provider.forecast("Shanghai")

    assert result.source == "mock"
    assert "Weather guidance:" in result.forecast
    assert "deterministic fallback" in result.forecast


@pytest.mark.anyio
async def test_weather_provider_fetches_open_meteo_forecast(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_client = FakeAsyncClient(
        [
            {
                "results": [
                    {
                        "name": "Shanghai",
                        "country": "China",
                        "latitude": 31.23,
                        "longitude": 121.47,
                    }
                ]
            },
            {
                "current": {"temperature_2m": 24.5, "wind_speed_10m": 12.0},
                "daily": {
                    "temperature_2m_max": [28.0],
                    "temperature_2m_min": [20.0],
                    "precipitation_probability_max": [30],
                },
            },
        ]
    )
    monkeypatch.setattr(httpx, "AsyncClient", lambda timeout=20.0: fake_client)

    provider = WeatherProvider(
        provider="open-meteo",
        base_url="https://api.open-meteo.com/v1",
        geocoding_url="https://geocoding-api.open-meteo.com/v1",
    )
    result = await provider.forecast("Shanghai")

    assert result.source == "open-meteo"
    assert result.location == "Shanghai, China"
    assert "Current temperature: 24.5 C" in result.forecast
    assert "Precipitation probability: 30%" in result.forecast
    assert fake_client.calls[0]["url"] == "https://geocoding-api.open-meteo.com/v1/search"
    assert fake_client.calls[1]["url"] == "https://api.open-meteo.com/v1/forecast"


@pytest.mark.anyio
async def test_weather_provider_falls_back_when_location_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_client = FakeAsyncClient([{"results": []}])
    monkeypatch.setattr(httpx, "AsyncClient", lambda timeout=20.0: fake_client)

    provider = WeatherProvider(
        provider="open-meteo",
        base_url="https://api.open-meteo.com/v1",
        geocoding_url="https://geocoding-api.open-meteo.com/v1",
    )
    result = await provider.forecast("Atlantis")

    assert result.source == "open-meteo:fallback"
    assert "Provider note:" in result.forecast
