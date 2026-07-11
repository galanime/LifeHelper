import os

from pydantic import BaseModel
from dotenv import load_dotenv
from pathlib import Path


load_dotenv()
load_dotenv(".env.local", override=True)


class Settings(BaseModel):
    app_name: str = os.getenv("APP_NAME", "LifeHelper API")
    cors_origins: list[str] = os.getenv(
        "CORS_ORIGINS",
        "http://127.0.0.1:5173,http://localhost:5173",
    ).split(",")
    session_backend: str = os.getenv("SESSION_BACKEND", "memory")
    model_name: str = os.getenv("MODEL_NAME", "gpt-4o-mini")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_base_url: str = os.getenv("OPENAI_BASE_URL", "")
    tavily_api_key: str = os.getenv("TAVILY_API_KEY", "")
    serpapi_api_key: str = os.getenv("SERPAPI_API_KEY", "")
    search_provider: str = os.getenv("SEARCH_PROVIDER", "mock")
    search_base_url: str = os.getenv("SEARCH_BASE_URL", "")
    weather_provider: str = os.getenv("WEATHER_PROVIDER", "mock")
    weather_base_url: str = os.getenv("WEATHER_BASE_URL", "")
    weather_geocoding_url: str = os.getenv("WEATHER_GEOCODING_URL", "")
    map_provider: str = os.getenv("MAP_PROVIDER", "mock")
    amap_api_key: str = os.getenv("AMAP_API_KEY", "")
    amap_base_url: str = os.getenv("AMAP_BASE_URL", "https://restapi.amap.com")
    baidu_map_api_key: str = os.getenv("BAIDU_MAP_API_KEY", "")
    baidu_map_base_url: str = os.getenv("BAIDU_MAP_BASE_URL", "https://api.map.baidu.com")
    database_url: str = os.getenv("DATABASE_URL", "")
    redis_url: str = os.getenv("REDIS_URL", "")
    use_celery: bool = os.getenv("USE_CELERY", "false").lower() == "true"
    celery_broker_url: str = os.getenv("CELERY_BROKER_URL", "")
    celery_result_backend: str = os.getenv("CELERY_RESULT_BACKEND", "")
    celery_task_queue: str = os.getenv("CELERY_TASK_QUEUE", "app.tasks.run_task")
    enable_auth: bool = os.getenv("ENABLE_AUTH", "false").lower() == "true"
    api_bearer_token: str = os.getenv("API_BEARER_TOKEN", "")
    evaluation_store_backend: str = os.getenv("EVALUATION_STORE_BACKEND", "jsonl")
    evaluation_store_path: str = os.getenv(
        "EVALUATION_STORE_PATH",
        str(Path(__file__).resolve().parents[1] / "data" / "evaluations.jsonl"),
    ) or str(Path(__file__).resolve().parents[1] / "data" / "evaluations.jsonl")
    debug_report_store_backend: str = os.getenv("DEBUG_REPORT_STORE_BACKEND", "jsonl")
    debug_report_store_path: str = os.getenv(
        "DEBUG_REPORT_STORE_PATH",
        str(Path(__file__).resolve().parents[1] / "data" / "debug_reports.jsonl"),
    ) or str(Path(__file__).resolve().parents[1] / "data" / "debug_reports.jsonl")


settings = Settings()
