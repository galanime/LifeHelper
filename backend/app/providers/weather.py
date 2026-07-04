from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx

from app.config import settings


@dataclass
class WeatherResult:
    location: str
    forecast: str
    source: str


class WeatherProvider:
    def __init__(
        self,
        provider: str | None = None,
        base_url: str | None = None,
        geocoding_url: str | None = None,
    ) -> None:
        self.provider = provider or settings.weather_provider
        self.base_url = base_url or settings.weather_base_url
        self.geocoding_url = geocoding_url or settings.weather_geocoding_url

    def is_configured(self) -> bool:
        if self.provider == "open-meteo":
            return bool(self.base_url and self.geocoding_url)
        return False

    async def forecast(self, location: str) -> WeatherResult:
        cleaned_location = " ".join(location.split()) or "the requested location"
        if not self.is_configured():
            return self._fallback_result(cleaned_location)

        try:
            coordinates = await self._geocode(cleaned_location)
            forecast = await self._forecast_for_coordinates(coordinates)
        except (httpx.HTTPError, ValueError, TypeError, KeyError) as exc:
            return self._fallback_result(
                cleaned_location,
                f"{self.provider} weather fallback: {exc.__class__.__name__}.",
            )

        return WeatherResult(
            location=coordinates["name"],
            forecast=forecast,
            source=self.provider,
        )

    async def _geocode(self, location: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.get(
                self.geocoding_url.rstrip("/") + "/search",
                params={"name": location, "count": 1, "language": "en", "format": "json"},
            )
            response.raise_for_status()
            data = response.json()

        results = data.get("results")
        if not isinstance(results, list) or not results:
            raise ValueError("Weather location was not found")

        first = results[0]
        if not isinstance(first, dict):
            raise ValueError("Weather geocoding result was malformed")

        latitude = first.get("latitude")
        longitude = first.get("longitude")
        if not isinstance(latitude, (int, float)) or not isinstance(longitude, (int, float)):
            raise ValueError("Weather geocoding result is missing coordinates")

        name = str(first.get("name") or location)
        country = str(first.get("country") or "").strip()
        return {
            "name": f"{name}, {country}" if country else name,
            "latitude": latitude,
            "longitude": longitude,
        }

    async def _forecast_for_coordinates(self, coordinates: dict[str, Any]) -> str:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.get(
                self.base_url.rstrip("/") + "/forecast",
                params={
                    "latitude": coordinates["latitude"],
                    "longitude": coordinates["longitude"],
                    "current": "temperature_2m,weather_code,wind_speed_10m",
                    "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
                    "forecast_days": 1,
                },
            )
            response.raise_for_status()
            data = response.json()

        current = data.get("current", {})
        daily = data.get("daily", {})
        if not isinstance(current, dict) or not isinstance(daily, dict):
            raise ValueError("Weather forecast payload was malformed")

        temperature = current.get("temperature_2m")
        wind = current.get("wind_speed_10m")
        max_temp = self._first_value(daily.get("temperature_2m_max"))
        min_temp = self._first_value(daily.get("temperature_2m_min"))
        precipitation = self._first_value(daily.get("precipitation_probability_max"))

        return "\n".join(
            [
                "Weather guidance:",
                f"- Current temperature: {temperature if temperature is not None else 'unknown'} C",
                f"- Today range: {min_temp if min_temp is not None else 'unknown'} C to {max_temp if max_temp is not None else 'unknown'} C",
                f"- Wind speed: {wind if wind is not None else 'unknown'} km/h",
                f"- Precipitation probability: {precipitation if precipitation is not None else 'unknown'}%",
                "- Data source: Open-Meteo live forecast.",
            ]
        )

    def _first_value(self, value: object) -> object:
        if isinstance(value, list) and value:
            return value[0]
        return None

    def _fallback_result(self, location: str, reason: str | None = None) -> WeatherResult:
        forecast = (
            "Weather guidance:\n"
            f"- Location/context: {location[:160]}\n"
            "- Forecast: mild conditions expected in the mock local mode.\n"
            "- Planning hint: prepare a light layer and keep an indoor backup option.\n"
            "- Data source: deterministic fallback; configure WEATHER_PROVIDER=open-meteo for live data."
        )
        if reason:
            forecast = f"{forecast}\n- Provider note: {reason}"
        source = "mock" if not self.is_configured() else f"{self.provider}:fallback"
        return WeatherResult(location=location, forecast=forecast, source=source)
