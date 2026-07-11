from app.agent.intents import IntentAnalyzer


def test_intent_analyzer_supports_chinese_search() -> None:
    analyzer = IntentAnalyzer()
    result = analyzer.analyze("帮我搜索上海周末一日游信息")
    assert result.category == "search"


def test_intent_analyzer_supports_chinese_planning() -> None:
    analyzer = IntentAnalyzer()
    result = analyzer.analyze("帮我安排一个上海周末行程")
    assert result.category == "planning"


def test_intent_analyzer_prioritizes_chinese_multi_tool_planning() -> None:
    analyzer = IntentAnalyzer()
    result = analyzer.analyze("帮我规划一个上海周六轻松出行方案，包含天气、交通、晚餐和一段总结笔记。")

    assert result.category == "planning"
    assert result.recommended_tools == [
        "web_search",
        "weather_lookup",
        "route_planner",
        "food_recommender",
        "calendar_manager",
        "note_generator",
    ]


def test_intent_analyzer_supports_weather_requests() -> None:
    analyzer = IntentAnalyzer()
    result = analyzer.analyze("What is the weather forecast for Shanghai this weekend?")

    assert result.category == "weather"
    assert result.recommended_tools == ["weather_lookup", "note_generator"]


def test_intent_analyzer_supports_route_requests() -> None:
    analyzer = IntentAnalyzer()
    result = analyzer.analyze("Give me transit directions from the Bund to Xintiandi")

    assert result.category == "route"
    assert result.recommended_tools == ["route_planner", "note_generator"]


def test_intent_analyzer_supports_food_requests() -> None:
    analyzer = IntentAnalyzer()
    result = analyzer.analyze("Recommend a restaurant and coffee stop near the Bund")

    assert result.category == "food"
    assert result.recommended_tools == ["food_recommender", "note_generator"]


def test_intent_analyzer_supports_deal_requests() -> None:
    analyzer = IntentAnalyzer()
    result = analyzer.analyze("Find a coupon and compare the price for brunch")

    assert result.category == "deal"
    assert result.recommended_tools == ["deal_finder", "note_generator"]


def test_intent_analyzer_supports_image_requests() -> None:
    analyzer = IntentAnalyzer()
    result = analyzer.analyze("Inspect this screenshot and summarize the visible layout")

    assert result.category == "image"
    assert result.recommended_tools == ["image_inspector", "note_generator"]
