import pytest

from app.providers.maps import MapProvider


@pytest.mark.anyio
async def test_map_provider_returns_route_fallback_when_unconfigured() -> None:
    provider = MapProvider(provider="mock", amap_key="", baidu_key="")

    result = await provider.route("外滩", "新天地")

    assert result.source == "mock"
    assert result.origin == "外滩"
    assert result.destination == "新天地"
    assert "Route guidance:" in result.summary
    assert "configure MAP_PROVIDER" in result.summary


@pytest.mark.anyio
async def test_map_provider_returns_places_fallback_when_unconfigured() -> None:
    provider = MapProvider(provider="mock", amap_key="", baidu_key="")

    result = await provider.places("咖啡", city="上海")

    assert result.source == "mock"
    assert result.query == "咖啡"
    assert result.city == "上海"
    assert result.places
    assert "上海咖啡" in result.places[0].name


def test_map_provider_reports_amap_configuration() -> None:
    provider = MapProvider(provider="amap", amap_key="test-key")

    assert provider.is_configured() is True


def test_map_provider_reports_baidu_configuration() -> None:
    provider = MapProvider(provider="baidu", baidu_key="test-key")

    assert provider.is_configured() is True
