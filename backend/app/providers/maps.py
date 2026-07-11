from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx

from app.config import settings


@dataclass
class MapRouteResult:
    origin: str
    destination: str
    summary: str
    source: str


@dataclass
class MapPlace:
    name: str
    address: str
    distance: str = ""
    category: str = ""
    tel: str = ""


@dataclass
class MapPlaceResult:
    query: str
    city: str
    places: list[MapPlace]
    source: str


class MapProvider:
    def __init__(
        self,
        provider: str | None = None,
        amap_key: str | None = None,
        baidu_key: str | None = None,
        amap_base_url: str | None = None,
        baidu_base_url: str | None = None,
    ) -> None:
        self.provider = provider or settings.map_provider
        self.amap_key = amap_key if amap_key is not None else settings.amap_api_key
        self.baidu_key = baidu_key if baidu_key is not None else settings.baidu_map_api_key
        self.amap_base_url = (amap_base_url or settings.amap_base_url).rstrip("/")
        self.baidu_base_url = (baidu_base_url or settings.baidu_map_base_url).rstrip("/")

    def is_configured(self) -> bool:
        if self.provider == "amap":
            return bool(self.amap_key and self.amap_base_url)
        if self.provider == "baidu":
            return bool(self.baidu_key and self.baidu_base_url)
        return False

    async def route(self, origin: str, destination: str, city: str = "上海", mode: str = "transit") -> MapRouteResult:
        origin = self._clean(origin) or "起点"
        destination = self._clean(destination) or "终点"
        city = self._clean(city) or "上海"
        mode = mode if mode in {"transit", "walking", "driving"} else "transit"
        if not self.is_configured():
            return self._fallback_route(origin, destination, mode)

        if self.provider == "amap":
            return await self._amap_route(origin, destination, city, mode)
        if self.provider == "baidu":
            return await self._baidu_route(origin, destination, city, mode)
        return self._fallback_route(origin, destination, mode, f"Unsupported map provider: {self.provider}")

    async def places(self, query: str, city: str = "上海", limit: int = 5) -> MapPlaceResult:
        query = self._clean(query) or "餐厅"
        city = self._clean(city) or "上海"
        limit = max(1, min(limit, 10))
        if not self.is_configured():
            return self._fallback_places(query, city)

        if self.provider == "amap":
            return await self._amap_places(query, city, limit)
        if self.provider == "baidu":
            return await self._baidu_places(query, city, limit)
        return self._fallback_places(query, city, f"Unsupported map provider: {self.provider}")

    async def _amap_route(self, origin: str, destination: str, city: str, mode: str) -> MapRouteResult:
        try:
            origin_location = await self._amap_geocode(origin, city)
            destination_location = await self._amap_geocode(destination, city)
            endpoint = {
                "transit": "/v3/direction/transit/integrated",
                "walking": "/v3/direction/walking",
                "driving": "/v3/direction/driving",
            }[mode]
            params: dict[str, str] = {
                "key": self.amap_key,
                "origin": origin_location,
                "destination": destination_location,
                "output": "json",
            }
            if mode == "transit":
                params["city"] = city
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.get(self.amap_base_url + endpoint, params=params)
                response.raise_for_status()
                data = response.json()
            self._ensure_amap_success(data)
            summary = self._format_amap_route(data, mode)
            return MapRouteResult(origin=origin, destination=destination, summary=summary, source="amap")
        except (httpx.HTTPError, ValueError, TypeError, KeyError) as exc:
            return self._fallback_route(origin, destination, mode, f"amap route fallback: {exc.__class__.__name__}.")

    async def _amap_geocode(self, address: str, city: str) -> str:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.get(
                self.amap_base_url + "/v3/geocode/geo",
                params={"key": self.amap_key, "address": address, "city": city, "output": "json"},
            )
            response.raise_for_status()
            data = response.json()
        self._ensure_amap_success(data)
        geocodes = data.get("geocodes")
        if not isinstance(geocodes, list) or not geocodes:
            raise ValueError(f"Map geocode not found: {address}")
        location = geocodes[0].get("location") if isinstance(geocodes[0], dict) else None
        if not isinstance(location, str) or "," not in location:
            raise ValueError(f"Map geocode missing coordinates: {address}")
        return location

    async def _amap_places(self, query: str, city: str, limit: int) -> MapPlaceResult:
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.get(
                    self.amap_base_url + "/v3/place/text",
                    params={
                        "key": self.amap_key,
                        "keywords": query,
                        "city": city,
                        "offset": str(limit),
                        "page": "1",
                        "extensions": "base",
                        "output": "json",
                    },
                )
                response.raise_for_status()
                data = response.json()
            self._ensure_amap_success(data)
            pois = data.get("pois")
            if not isinstance(pois, list):
                raise ValueError("Map POI payload was malformed")
            places = [
                MapPlace(
                    name=str(item.get("name") or "未知地点"),
                    address=str(item.get("address") or "地址未提供"),
                    distance=str(item.get("distance") or ""),
                    category=str(item.get("type") or ""),
                    tel=str(item.get("tel") or ""),
                )
                for item in pois[:limit]
                if isinstance(item, dict)
            ]
            if not places:
                raise ValueError("Map POI search returned no places")
            return MapPlaceResult(query=query, city=city, places=places, source="amap")
        except (httpx.HTTPError, ValueError, TypeError, KeyError) as exc:
            return self._fallback_places(query, city, f"amap POI fallback: {exc.__class__.__name__}.")

    async def _baidu_route(self, origin: str, destination: str, city: str, mode: str) -> MapRouteResult:
        try:
            origin_location = await self._baidu_geocode(origin, city)
            destination_location = await self._baidu_geocode(destination, city)
            endpoint = {
                "transit": "/directionlite/v1/transit",
                "walking": "/directionlite/v1/walking",
                "driving": "/directionlite/v1/driving",
            }[mode]
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.get(
                    self.baidu_base_url + endpoint,
                    params={
                        "ak": self.baidu_key,
                        "origin": origin_location,
                        "destination": destination_location,
                        "coord_type": "bd09ll",
                        "ret_coordtype": "bd09ll",
                    },
                )
                response.raise_for_status()
                data = response.json()
            self._ensure_baidu_success(data)
            summary = self._format_baidu_route(data, mode)
            return MapRouteResult(origin=origin, destination=destination, summary=summary, source="baidu")
        except (httpx.HTTPError, ValueError, TypeError, KeyError) as exc:
            return self._fallback_route(origin, destination, mode, f"baidu route fallback: {exc.__class__.__name__}.")

    async def _baidu_geocode(self, address: str, city: str) -> str:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.get(
                self.baidu_base_url + "/geocoding/v3/",
                params={"ak": self.baidu_key, "address": address, "city": city, "output": "json"},
            )
            response.raise_for_status()
            data = response.json()
        self._ensure_baidu_success(data)
        location = data.get("result", {}).get("location")
        if not isinstance(location, dict):
            raise ValueError(f"Map geocode not found: {address}")
        lat = location.get("lat")
        lng = location.get("lng")
        if not isinstance(lat, (int, float)) or not isinstance(lng, (int, float)):
            raise ValueError(f"Map geocode missing coordinates: {address}")
        return f"{lat},{lng}"

    async def _baidu_places(self, query: str, city: str, limit: int) -> MapPlaceResult:
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.get(
                    self.baidu_base_url + "/place/v2/search",
                    params={
                        "ak": self.baidu_key,
                        "query": query,
                        "region": city,
                        "scope": "2",
                        "page_size": str(limit),
                        "page_num": "0",
                        "output": "json",
                    },
                )
                response.raise_for_status()
                data = response.json()
            self._ensure_baidu_success(data)
            results = data.get("results")
            if not isinstance(results, list):
                raise ValueError("Map POI payload was malformed")
            places = [
                MapPlace(
                    name=str(item.get("name") or "未知地点"),
                    address=str(item.get("address") or "地址未提供"),
                    distance=str(item.get("detail_info", {}).get("distance") or "") if isinstance(item.get("detail_info"), dict) else "",
                    category=str(item.get("detail_info", {}).get("tag") or "") if isinstance(item.get("detail_info"), dict) else "",
                    tel=str(item.get("telephone") or ""),
                )
                for item in results[:limit]
                if isinstance(item, dict)
            ]
            if not places:
                raise ValueError("Map POI search returned no places")
            return MapPlaceResult(query=query, city=city, places=places, source="baidu")
        except (httpx.HTTPError, ValueError, TypeError, KeyError) as exc:
            return self._fallback_places(query, city, f"baidu POI fallback: {exc.__class__.__name__}.")

    def _format_amap_route(self, data: dict[str, Any], mode: str) -> str:
        route = data.get("route")
        if not isinstance(route, dict):
            raise ValueError("Map route payload was malformed")
        if mode == "transit":
            transits = route.get("transits")
            if not isinstance(transits, list) or not transits:
                raise ValueError("Map transit route not found")
            first = transits[0]
            if not isinstance(first, dict):
                raise ValueError("Map transit route was malformed")
            segments = first.get("segments") if isinstance(first.get("segments"), list) else []
            lines = [
                "Live route guidance:",
                f"- Mode: public transit",
                f"- Duration: {self._minutes(first.get('duration'))}",
                f"- Walking distance: {first.get('walking_distance') or 'unknown'} m",
                f"- Cost: {first.get('cost') or 'unknown'} CNY",
            ]
            for index, segment in enumerate(segments[:4], start=1):
                if not isinstance(segment, dict):
                    continue
                bus = segment.get("bus") if isinstance(segment.get("bus"), dict) else {}
                buslines = bus.get("buslines") if isinstance(bus.get("buslines"), list) else []
                if buslines and isinstance(buslines[0], dict):
                    line_name = buslines[0].get("name") or "transit line"
                    departure = buslines[0].get("departure_stop", {}).get("name") if isinstance(buslines[0].get("departure_stop"), dict) else ""
                    arrival = buslines[0].get("arrival_stop", {}).get("name") if isinstance(buslines[0].get("arrival_stop"), dict) else ""
                    lines.append(f"- Segment {index}: {line_name} {departure} -> {arrival}".strip())
            lines.append("- Data source: AMap live direction API.")
            return "\n".join(lines)

        paths = route.get("paths")
        if not isinstance(paths, list) or not paths:
            raise ValueError("Map route not found")
        first = paths[0]
        if not isinstance(first, dict):
            raise ValueError("Map route was malformed")
        steps = first.get("steps") if isinstance(first.get("steps"), list) else []
        lines = [
            "Live route guidance:",
            f"- Mode: {mode}",
            f"- Duration: {self._minutes(first.get('duration'))}",
            f"- Distance: {first.get('distance') or 'unknown'} m",
        ]
        for index, step in enumerate(steps[:5], start=1):
            instruction = step.get("instruction") if isinstance(step, dict) else None
            if instruction:
                lines.append(f"- Step {index}: {instruction}")
        lines.append("- Data source: AMap live direction API.")
        return "\n".join(lines)

    def _format_baidu_route(self, data: dict[str, Any], mode: str) -> str:
        result = data.get("result")
        if not isinstance(result, dict):
            raise ValueError("Map route payload was malformed")
        routes = result.get("routes")
        if not isinstance(routes, list) or not routes:
            raise ValueError("Map route not found")
        first = routes[0]
        if not isinstance(first, dict):
            raise ValueError("Map route was malformed")
        steps = first.get("steps") if isinstance(first.get("steps"), list) else []
        lines = [
            "Live route guidance:",
            f"- Mode: {mode}",
            f"- Duration: {self._minutes(first.get('duration'))}",
            f"- Distance: {first.get('distance') or 'unknown'} m",
        ]
        for index, step in enumerate(steps[:5], start=1):
            instruction = step.get("instruction") if isinstance(step, dict) else None
            if isinstance(instruction, str) and instruction:
                lines.append(f"- Step {index}: {self._strip_html(instruction)}")
        lines.append("- Data source: Baidu Map live direction API.")
        return "\n".join(lines)

    def _ensure_amap_success(self, data: dict[str, Any]) -> None:
        if str(data.get("status")) != "1":
            raise ValueError(str(data.get("info") or "AMap API request failed"))

    def _ensure_baidu_success(self, data: dict[str, Any]) -> None:
        if int(data.get("status", -1)) != 0:
            raise ValueError(str(data.get("message") or data.get("msg") or "Baidu Map API request failed"))

    def _fallback_route(self, origin: str, destination: str, mode: str, reason: str | None = None) -> MapRouteResult:
        lines = [
            "Route guidance:",
            f"- Origin: {origin}",
            f"- Destination: {destination}",
            f"- Suggested mode: {mode if mode != 'transit' else 'public transit'}",
            "- Backup option: use ride-hailing if transfer time or weather becomes unfavorable.",
            "- Planning hint: verify live traffic before departure.",
            "- Data source: deterministic fallback; configure MAP_PROVIDER with a map API key for live route data.",
        ]
        if reason:
            lines.append(f"- Provider note: {reason}")
        source = "mock" if not self.is_configured() else f"{self.provider}:fallback"
        return MapRouteResult(origin=origin, destination=destination, summary="\n".join(lines), source=source)

    def _fallback_places(self, query: str, city: str, reason: str | None = None) -> MapPlaceResult:
        places = [
            MapPlace(name=f"{city}{query}备选 1", address="请配置真实地图 API 获取实时地址", category="fallback"),
            MapPlace(name=f"{city}{query}备选 2", address="请配置真实地图 API 获取实时地址", category="fallback"),
        ]
        if reason:
            places.append(MapPlace(name="Provider note", address=reason, category="diagnostic"))
        source = "mock" if not self.is_configured() else f"{self.provider}:fallback"
        return MapPlaceResult(query=query, city=city, places=places, source=source)

    def _minutes(self, seconds: object) -> str:
        try:
            value = int(float(str(seconds)))
        except (TypeError, ValueError):
            return "unknown"
        return f"{max(round(value / 60), 1)} min"

    def _clean(self, value: str) -> str:
        return " ".join(str(value).split())

    def _strip_html(self, value: str) -> str:
        return value.replace("<b>", "").replace("</b>", "").replace("<br/>", " ").replace("<br>", " ")
