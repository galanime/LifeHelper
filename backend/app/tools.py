from dataclasses import dataclass
from datetime import datetime

from app.providers.search import SearchProvider
from app.providers.llm import LLMProvider
from app.providers.weather import WeatherProvider


@dataclass
class ToolResult:
    name: str
    output: str


@dataclass
class CalendarEvent:
    title: str
    start: str
    end: str
    location: str = ""
    reminder_minutes: int | None = None


class SearchTool:
    name = "web_search"
    description = "Searches for reference information and extracts highlights."
    category = "research"

    def __init__(self) -> None:
        self.search_provider = SearchProvider()

    async def run(self, query: str) -> ToolResult:
        result = await self.search_provider.search(query)
        return ToolResult(
            name=self.name,
            output=f"[{result.source}] {result.answer}",
        )


class CalendarTool:
    name = "calendar_manager"
    description = "Builds plans, checks conflicts, and organizes time blocks."
    category = "planning"

    def __init__(self) -> None:
        self.llm_provider = LLMProvider()
        self.events: list[CalendarEvent] = []

    async def run(
        self,
        action: str,
        context: str = "",
        title: str = "",
        start: str = "",
        end: str = "",
        location: str = "",
        reminder_minutes: int | None = None,
    ) -> ToolResult:
        if action == "add_event":
            event = self._build_event(title, start, end, location, reminder_minutes)
            conflicts = self._find_conflicts(event)
            self.events.append(event)
            output = self._format_event_added(event, conflicts)
            return ToolResult(name=self.name, output=output)

        if action == "list_events":
            return ToolResult(name=self.name, output=self._format_event_list())

        if action == "check_conflict":
            event = self._build_event(title, start, end, location, reminder_minutes)
            conflicts = self._find_conflicts(event)
            return ToolResult(name=self.name, output=self._format_conflicts(event, conflicts))

        if action == "set_reminder":
            output = self._set_reminder(title, reminder_minutes)
            return ToolResult(name=self.name, output=output)

        cleaned_context = " ".join(context.split()) or "the user's request"
        output = await self.llm_provider.generate_plan(action, cleaned_context)
        return ToolResult(
            name=self.name,
            output=output,
        )

    def _build_event(
        self,
        title: str,
        start: str,
        end: str,
        location: str,
        reminder_minutes: int | None,
    ) -> CalendarEvent:
        event_title = " ".join(title.split()) or "Untitled event"
        self._parse_time(start, "start")
        self._parse_time(end, "end")
        if self._parse_time(start, "start") >= self._parse_time(end, "end"):
            raise ValueError("Calendar event end time must be after start time")

        return CalendarEvent(
            title=event_title,
            start=start,
            end=end,
            location=" ".join(location.split()),
            reminder_minutes=reminder_minutes,
        )

    def _parse_time(self, value: str, label: str) -> datetime:
        if not value.strip():
            raise ValueError(f"Calendar event {label} time is required")

        try:
            return datetime.fromisoformat(value)
        except ValueError as exc:
            raise ValueError(f"Calendar event {label} time must use ISO format") from exc

    def _find_conflicts(self, candidate: CalendarEvent) -> list[CalendarEvent]:
        candidate_start = self._parse_time(candidate.start, "start")
        candidate_end = self._parse_time(candidate.end, "end")
        conflicts: list[CalendarEvent] = []

        for event in self.events:
            event_start = self._parse_time(event.start, "start")
            event_end = self._parse_time(event.end, "end")
            if candidate_start < event_end and candidate_end > event_start:
                conflicts.append(event)

        return conflicts

    def _format_event_added(self, event: CalendarEvent, conflicts: list[CalendarEvent]) -> str:
        conflict_line = (
            f"- Conflict check: overlaps with {', '.join(item.title for item in conflicts)}"
            if conflicts
            else "- Conflict check: no overlaps found"
        )
        reminder_line = (
            f"- Reminder: {event.reminder_minutes} minutes before"
            if event.reminder_minutes is not None
            else "- Reminder: not set"
        )
        location_line = f"- Location: {event.location}" if event.location else "- Location: not set"
        return "\n".join(
            [
                "Calendar event added:",
                f"- Title: {event.title}",
                f"- Time: {event.start} -> {event.end}",
                location_line,
                reminder_line,
                conflict_line,
            ]
        )

    def _format_event_list(self) -> str:
        if not self.events:
            return "Calendar events:\n- No events scheduled"

        lines = ["Calendar events:"]
        for event in sorted(self.events, key=lambda item: self._parse_time(item.start, "start")):
            location = f" @ {event.location}" if event.location else ""
            reminder = (
                f" (reminder: {event.reminder_minutes} min)"
                if event.reminder_minutes is not None
                else ""
            )
            lines.append(f"- {event.start} -> {event.end}: {event.title}{location}{reminder}")
        return "\n".join(lines)

    def _format_conflicts(self, event: CalendarEvent, conflicts: list[CalendarEvent]) -> str:
        if not conflicts:
            return (
                "Calendar conflict check:\n"
                f"- Candidate: {event.title} ({event.start} -> {event.end})\n"
                "- Result: no overlaps found"
            )

        conflict_lines = [f"- {item.title} ({item.start} -> {item.end})" for item in conflicts]
        return "\n".join(
            [
                "Calendar conflict check:",
                f"- Candidate: {event.title} ({event.start} -> {event.end})",
                "- Result: overlaps found",
                *conflict_lines,
            ]
        )

    def _set_reminder(self, title: str, reminder_minutes: int | None) -> str:
        event_title = " ".join(title.split())
        if not event_title:
            raise ValueError("Calendar reminder title is required")
        if reminder_minutes is None or reminder_minutes < 0:
            raise ValueError("Calendar reminder minutes must be zero or greater")

        for event in self.events:
            if event.title.lower() == event_title.lower():
                event.reminder_minutes = reminder_minutes
                return "\n".join(
                    [
                        "Calendar reminder set:",
                        f"- Title: {event.title}",
                        f"- Reminder: {reminder_minutes} minutes before",
                    ]
                )

        raise ValueError(f"Calendar event not found: {event_title}")


class WeatherTool:
    name = "weather_lookup"
    description = "Provides local-friendly weather guidance with deterministic fallback data."
    category = "utility"

    def __init__(self) -> None:
        self.llm_provider = LLMProvider()
        self.weather_provider = WeatherProvider()

    async def run(self, location: str) -> ToolResult:
        cleaned_location = " ".join(location.split()) or "the requested location"
        weather_result = await self.weather_provider.forecast(cleaned_location)
        if weather_result.source == "open-meteo":
            return ToolResult(
                name=self.name,
                output=f"{weather_result.forecast}\n- Location: {weather_result.location}",
            )

        fallback = (
            "Weather guidance:\n"
            f"- Location/context: {cleaned_location[:160]}\n"
            "- Forecast: mild conditions expected in the mock local mode.\n"
            "- Planning hint: prepare a light layer and keep an indoor backup option.\n"
            "- Data source: deterministic fallback; configure a real weather provider later for live data."
        )
        output = await self.llm_provider.generate_tool_guidance(
            "Weather guidance",
            cleaned_location,
            [
                "likely weather implications",
                "packing or scheduling advice",
                "uncertainty and backup plan",
            ],
            fallback,
        )
        return ToolResult(
            name=self.name,
            output=output,
        )


class RouteTool:
    name = "route_planner"
    description = "Builds local-friendly route options with deterministic fallback guidance."
    category = "utility"

    def __init__(self) -> None:
        self.llm_provider = LLMProvider()

    async def run(self, request: str) -> ToolResult:
        cleaned_request = " ".join(request.split()) or "the requested route"
        fallback = (
            "Route guidance:\n"
            f"- Route/context: {cleaned_request[:160]}\n"
            "- Suggested mode: start with public transit, then use walking for the final leg.\n"
            "- Backup option: use ride-hailing if transfer time or weather becomes unfavorable.\n"
            "- Planning hint: group nearby stops before crossing town to reduce backtracking.\n"
            "- Data source: deterministic fallback; configure a real maps provider later for live routes."
        )
        output = await self.llm_provider.generate_tool_guidance(
            "Route guidance",
            cleaned_request,
            [
                "primary route option",
                "backup route option",
                "transfer, walking, and timing caveats",
            ],
            fallback,
        )
        return ToolResult(
            name=self.name,
            output=output,
        )


class FoodTool:
    name = "food_recommender"
    description = "Suggests local-friendly dining options with deterministic fallback guidance."
    category = "lifestyle"

    def __init__(self) -> None:
        self.llm_provider = LLMProvider()

    async def run(self, request: str) -> ToolResult:
        cleaned_request = " ".join(request.split()) or "the requested dining context"
        fallback = (
            "Food recommendations:\n"
            f"- Dining context: {cleaned_request[:160]}\n"
            "- Option 1: choose a neighborhood noodle or dumpling spot for a quick local meal.\n"
            "- Option 2: add a cafe stop near the main route for rest and note-taking.\n"
            "- Option 3: reserve one flexible dinner choice so the plan can adapt to energy and weather.\n"
            "- Data source: deterministic fallback; configure a real local review provider later for live picks."
        )
        output = await self.llm_provider.generate_tool_guidance(
            "Food recommendations",
            cleaned_request,
            [
                "nearby dining options",
                "coffee or rest stop",
                "reservation, timing, and budget caveats",
            ],
            fallback,
        )
        return ToolResult(
            name=self.name,
            output=output,
        )


class DealTool:
    name = "deal_finder"
    description = "Provides coupon and price-comparison guidance with deterministic fallback data."
    category = "shopping"

    def __init__(self) -> None:
        self.llm_provider = LLMProvider()

    async def run(self, request: str) -> ToolResult:
        cleaned_request = " ".join(request.split()) or "the requested shopping context"
        fallback = (
            "Deal guidance:\n"
            f"- Shopping context: {cleaned_request[:160]}\n"
            "- Checkpoint 1: compare the baseline price before trusting a discount label.\n"
            "- Checkpoint 2: look for bundle, off-peak, or membership coupons before checkout.\n"
            "- Checkpoint 3: verify cancellation rules, expiration time, and minimum spend.\n"
            "- Data source: deterministic fallback; configure a real deals provider later for live offers."
        )
        output = await self.llm_provider.generate_tool_guidance(
            "Deal guidance",
            cleaned_request,
            [
                "baseline price comparison",
                "coupon and bundle opportunities",
                "expiration, refund, and minimum-spend caveats",
            ],
            fallback,
        )
        return ToolResult(
            name=self.name,
            output=output,
        )


class ImageTool:
    name = "image_inspector"
    description = "Turns image or screenshot context into structured visual-inspection guidance."
    category = "multimodal"

    def __init__(self) -> None:
        self.llm_provider = LLMProvider()

    async def run(self, request: str) -> ToolResult:
        cleaned_request = " ".join(request.split()) or "the provided visual context"
        fallback = (
            "Visual inspection guidance:\n"
            f"- Visual context: {cleaned_request[:160]}\n"
            "- Observation focus: identify visible objects, layout, text regions, and likely user intent.\n"
            "- Quality check: flag blur, crop, low contrast, or missing image data before making claims.\n"
            "- Response hint: separate confirmed observations from assumptions.\n"
            "- Data source: deterministic fallback; configure a vision-capable model later for real image input."
        )
        output = await self.llm_provider.generate_tool_guidance(
            "Visual inspection guidance",
            cleaned_request,
            [
                "visible layout or objects",
                "quality limitations",
                "confirmed observations vs assumptions",
            ],
            fallback,
        )
        return ToolResult(
            name=self.name,
            output=output,
        )


class NoteTool:
    name = "note_generator"
    description = "Turns raw content into a structured answer or notes."
    category = "writing"

    def __init__(self) -> None:
        self.llm_provider = LLMProvider()

    async def run(self, content: str) -> ToolResult:
        sections = await self.llm_provider.generate_notes(content)
        return ToolResult(
            name=self.name,
            output=sections,
        )
