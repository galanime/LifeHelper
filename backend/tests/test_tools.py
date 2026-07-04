import pytest

from app.tools import CalendarTool, DealTool, FoodTool, ImageTool, NoteTool, RouteTool, SearchTool, WeatherTool


@pytest.mark.anyio
async def test_calendar_tool_returns_structured_schedule() -> None:
    tool = CalendarTool()
    tool.llm_provider.api_key = ""
    tool.llm_provider.base_url = ""

    result = await tool.run("draft_plan", context="Bund skyline, food stops, and evening walk")

    assert result.name == "calendar_manager"
    assert "Suggested schedule:" in result.output
    assert "09:00 - Kickoff and confirm priorities" in result.output
    assert "Planning notes:" in result.output


@pytest.mark.anyio
async def test_calendar_tool_adds_and_lists_events() -> None:
    tool = CalendarTool()

    added = await tool.run(
        "add_event",
        title="Interview prep",
        start="2026-06-18T09:00:00",
        end="2026-06-18T10:00:00",
        location="Home desk",
        reminder_minutes=30,
    )
    listed = await tool.run("list_events")

    assert "Calendar event added:" in added.output
    assert "- Conflict check: no overlaps found" in added.output
    assert "Interview prep" in listed.output
    assert "Home desk" in listed.output
    assert "reminder: 30 min" in listed.output


@pytest.mark.anyio
async def test_calendar_tool_detects_conflicts_without_adding_candidate() -> None:
    tool = CalendarTool()
    await tool.run(
        "add_event",
        title="Morning review",
        start="2026-06-18T09:00:00",
        end="2026-06-18T10:00:00",
    )

    conflict = await tool.run(
        "check_conflict",
        title="Portfolio walkthrough",
        start="2026-06-18T09:30:00",
        end="2026-06-18T10:30:00",
    )
    listed = await tool.run("list_events")

    assert "Calendar conflict check:" in conflict.output
    assert "- Result: overlaps found" in conflict.output
    assert "Morning review" in conflict.output
    assert "Portfolio walkthrough" not in listed.output


@pytest.mark.anyio
async def test_calendar_tool_sets_reminders_on_existing_events() -> None:
    tool = CalendarTool()
    await tool.run(
        "add_event",
        title="Demo recording",
        start="2026-06-18T14:00:00",
        end="2026-06-18T15:00:00",
    )

    reminder = await tool.run("set_reminder", title="demo recording", reminder_minutes=15)
    listed = await tool.run("list_events")

    assert "Calendar reminder set:" in reminder.output
    assert "- Reminder: 15 minutes before" in reminder.output
    assert "reminder: 15 min" in listed.output


@pytest.mark.anyio
async def test_calendar_tool_rejects_invalid_event_time() -> None:
    tool = CalendarTool()

    with pytest.raises(ValueError, match="end time must be after start time"):
        await tool.run(
            "add_event",
            title="Broken event",
            start="2026-06-18T10:00:00",
            end="2026-06-18T09:00:00",
        )


@pytest.mark.anyio
async def test_note_tool_returns_structured_notes() -> None:
    tool = NoteTool()
    tool.llm_provider.api_key = ""
    tool.llm_provider.base_url = ""

    result = await tool.run("Collect reference information\nBuild a realistic day itinerary")

    assert result.name == "note_generator"
    assert "Structured notes:" in result.output
    assert "- Summary: Mock LLM summary" in result.output
    assert "- Key point 1:" in result.output
    assert "- Recommended next step:" in result.output


@pytest.mark.anyio
async def test_search_tool_prefixes_provider_source() -> None:
    tool = SearchTool()
    tool.search_provider.provider = "mock"
    tool.search_provider.base_url = ""

    result = await tool.run("Shanghai weekend trip")

    assert result.name == "web_search"
    assert result.output.startswith("[mock]")


@pytest.mark.anyio
async def test_weather_tool_returns_deterministic_guidance() -> None:
    tool = WeatherTool()
    tool.llm_provider.api_key = ""
    tool.llm_provider.base_url = ""

    result = await tool.run("Shanghai weekend")

    assert result.name == "weather_lookup"
    assert "Weather guidance:" in result.output
    assert "Shanghai weekend" in result.output
    assert "deterministic fallback" in result.output


@pytest.mark.anyio
async def test_weather_tool_uses_live_weather_provider_when_configured() -> None:
    class FakeWeatherProvider:
        async def forecast(self, location: str):
            class Result:
                source = "open-meteo"
                forecast = "Weather guidance:\n- Current temperature: 24.5 C"
                location = "Shanghai, China"

            return Result()

    tool = WeatherTool()
    tool.weather_provider = FakeWeatherProvider()

    result = await tool.run("Shanghai")

    assert result.name == "weather_lookup"
    assert "Current temperature: 24.5 C" in result.output
    assert "Location: Shanghai, China" in result.output


@pytest.mark.anyio
async def test_route_tool_returns_deterministic_guidance() -> None:
    tool = RouteTool()
    tool.llm_provider.api_key = ""
    tool.llm_provider.base_url = ""

    result = await tool.run("Bund to Xintiandi")

    assert result.name == "route_planner"
    assert "Route guidance:" in result.output
    assert "Bund to Xintiandi" in result.output
    assert "deterministic fallback" in result.output


@pytest.mark.anyio
async def test_food_tool_returns_deterministic_guidance() -> None:
    tool = FoodTool()
    tool.llm_provider.api_key = ""
    tool.llm_provider.base_url = ""

    result = await tool.run("Bund coffee and dinner")

    assert result.name == "food_recommender"
    assert "Food recommendations:" in result.output
    assert "Bund coffee and dinner" in result.output
    assert "deterministic fallback" in result.output


@pytest.mark.anyio
async def test_deal_tool_returns_deterministic_guidance() -> None:
    tool = DealTool()
    tool.llm_provider.api_key = ""
    tool.llm_provider.base_url = ""

    result = await tool.run("brunch coupon")

    assert result.name == "deal_finder"
    assert "Deal guidance:" in result.output
    assert "brunch coupon" in result.output
    assert "deterministic fallback" in result.output


@pytest.mark.anyio
async def test_image_tool_returns_deterministic_guidance() -> None:
    tool = ImageTool()
    tool.llm_provider.api_key = ""
    tool.llm_provider.base_url = ""

    result = await tool.run("screenshot of a travel planning app")

    assert result.name == "image_inspector"
    assert "Visual inspection guidance:" in result.output
    assert "screenshot of a travel planning app" in result.output
    assert "deterministic fallback" in result.output


@pytest.mark.anyio
async def test_utility_tools_can_use_provider_guidance() -> None:
    class FakeProvider:
        api_key = "test-key"
        base_url = "https://llm.example"
        calls: list[tuple[str, str, list[str], str]] = []

        async def generate_tool_guidance(
            self,
            tool_label: str,
            request: str,
            focus_points: list[str],
            fallback: str,
        ) -> str:
            self.calls.append((tool_label, request, focus_points, fallback))
            return f"{tool_label}:\n- provider guidance for {request}"

    provider = FakeProvider()
    tool = WeatherTool()
    tool.llm_provider = provider

    result = await tool.run("Shanghai weekend")

    assert result.output == "Weather guidance:\n- provider guidance for Shanghai weekend"
    assert provider.calls[0][0] == "Weather guidance"
    assert "packing" in provider.calls[0][2][1]
