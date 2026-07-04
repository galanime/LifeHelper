from dataclasses import dataclass


@dataclass
class IntentResult:
    category: str
    confidence: float
    entities: list[str]
    recommended_tools: list[str]


class IntentAnalyzer:
    def analyze(self, message: str) -> IntentResult:
        text = message.lower()

        if any(keyword in text for keyword in ["weather", "forecast", "temperature"]):
            return IntentResult(
                category="weather",
                confidence=0.86,
                entities=["weather_request"],
                recommended_tools=["weather_lookup", "note_generator"],
            )

        if any(keyword in text for keyword in ["route", "transit", "navigation", "directions", "commute"]):
            return IntentResult(
                category="route",
                confidence=0.86,
                entities=["route_request"],
                recommended_tools=["route_planner", "note_generator"],
            )

        if any(keyword in text for keyword in ["coupon", "discount", "deal", "price", "compare", "promo"]):
            return IntentResult(
                category="deal",
                confidence=0.84,
                entities=["deal_request"],
                recommended_tools=["deal_finder", "note_generator"],
            )

        if any(keyword in text for keyword in ["image", "photo", "screenshot", "visual", "picture"]):
            return IntentResult(
                category="image",
                confidence=0.84,
                entities=["image_request"],
                recommended_tools=["image_inspector", "note_generator"],
            )

        if any(keyword in text for keyword in ["food", "restaurant", "dining", "meal", "coffee", "brunch"]):
            return IntentResult(
                category="food",
                confidence=0.84,
                entities=["food_request"],
                recommended_tools=["food_recommender", "note_generator"],
            )

        if any(
            keyword in text
            for keyword in ["search", "find", "query", "look up", "info", "搜索", "查询", "找", "信息"]
        ):
            return IntentResult(
                category="search",
                confidence=0.90,
                entities=["information_request"],
                recommended_tools=["web_search", "note_generator"],
            )

        if any(
            keyword in text
            for keyword in ["plan", "schedule", "trip", "arrange", "remind", "计划", "安排", "行程", "提醒"]
        ):
            return IntentResult(
                category="planning",
                confidence=0.88,
                entities=["planning_request"],
                recommended_tools=["web_search", "calendar_manager", "note_generator"],
            )

        return IntentResult(
            category="summarize",
            confidence=0.72,
            entities=["general_request"],
            recommended_tools=["note_generator"],
        )
