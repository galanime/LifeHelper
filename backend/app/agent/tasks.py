from dataclasses import dataclass, field


@dataclass
class TaskNode:
    id: str
    title: str
    tool: str
    depends_on: list[str] = field(default_factory=list)


class TaskDecomposer:
    def decompose(self, intent: str) -> list[TaskNode]:
        if intent == "search":
            return [
                TaskNode(id="task-search", title="Collect reference information", tool="web_search"),
                TaskNode(
                    id="task-summary",
                    title="Summarize findings",
                    tool="note_generator",
                    depends_on=["task-search"],
                ),
            ]

        if intent == "planning":
            return [
                TaskNode(id="task-search", title="Collect planning context", tool="web_search"),
                TaskNode(id="task-weather", title="Check weather constraints", tool="weather_lookup"),
                TaskNode(id="task-route", title="Plan route options", tool="route_planner"),
                TaskNode(id="task-food", title="Find local dining candidates", tool="food_recommender"),
                TaskNode(
                    id="task-plan",
                    title="Build draft plan",
                    tool="calendar_manager",
                    depends_on=["task-search", "task-weather", "task-route", "task-food"],
                ),
                TaskNode(
                    id="task-summary",
                    title="Compose final answer",
                    tool="note_generator",
                    depends_on=["task-plan"],
                ),
            ]

        if intent == "weather":
            return [
                TaskNode(id="task-weather", title="Check weather context", tool="weather_lookup"),
                TaskNode(
                    id="task-summary",
                    title="Summarize weather guidance",
                    tool="note_generator",
                    depends_on=["task-weather"],
                ),
            ]

        if intent == "route":
            return [
                TaskNode(id="task-route", title="Draft route options", tool="route_planner"),
                TaskNode(
                    id="task-summary",
                    title="Summarize route guidance",
                    tool="note_generator",
                    depends_on=["task-route"],
                ),
            ]

        if intent == "food":
            return [
                TaskNode(id="task-food", title="Recommend food options", tool="food_recommender"),
                TaskNode(
                    id="task-summary",
                    title="Summarize food guidance",
                    tool="note_generator",
                    depends_on=["task-food"],
                ),
            ]

        if intent == "deal":
            return [
                TaskNode(id="task-deal", title="Find deal guidance", tool="deal_finder"),
                TaskNode(
                    id="task-summary",
                    title="Summarize shopping guidance",
                    tool="note_generator",
                    depends_on=["task-deal"],
                ),
            ]

        if intent == "image":
            return [
                TaskNode(id="task-image", title="Inspect visual context", tool="image_inspector"),
                TaskNode(
                    id="task-summary",
                    title="Summarize visual insights",
                    tool="note_generator",
                    depends_on=["task-image"],
                ),
            ]

        return [
            TaskNode(id="task-summary", title="Summarize request", tool="note_generator"),
        ]
