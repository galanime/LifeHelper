from app.agent.session import (
    MemorySessionStore,
    PostgresSessionStore,
    RedisSessionStore,
    SessionManager,
)
from app.schemas import SessionSnapshot


class FakeRedisClient:
    def __init__(self) -> None:
        self.store: dict[str, str] = {}

    def get(self, key: str) -> str | None:
        return self.store.get(key)

    def set(self, key: str, value: str) -> None:
        self.store[key] = value


class FakeCursor:
    def __init__(self, state: dict[str, dict]) -> None:
        self.state = state
        self.last_row: dict | None = None

    def __enter__(self) -> "FakeCursor":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None

    def execute(self, query: str, params=None) -> None:
        if "SELECT payload" in query:
            session_id = params[0]
            payload = self.state.get(session_id)
            self.last_row = {"payload": payload} if payload else None
        elif "INSERT INTO agent_sessions" in query:
            session_id, payload = params
            self.state[session_id] = payload

    def fetchone(self):
        return self.last_row


class FakeConnection:
    def __init__(self, state: dict[str, dict]) -> None:
        self.state = state

    def __enter__(self) -> "FakeConnection":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None

    def cursor(self) -> FakeCursor:
        return FakeCursor(self.state)

    def commit(self) -> None:
        return None


def test_memory_session_store_round_trip() -> None:
    store = MemorySessionStore()
    snapshot = SessionSnapshot(session_id="demo", messages=["hello"])

    store.save(snapshot)
    result = store.resume("demo")

    assert result.messages == ["hello"]


def test_session_manager_uses_custom_store() -> None:
    store = MemorySessionStore()
    manager = SessionManager(store=store)
    snapshot = SessionSnapshot(session_id="demo", messages=["hello"])

    manager.save(snapshot)
    result = manager.resume("demo")

    assert result.messages == ["hello"]


def test_redis_session_store_round_trip_with_fake_client() -> None:
    store = RedisSessionStore(redis_url="redis://localhost:6379/0", client=FakeRedisClient())
    snapshot = SessionSnapshot(session_id="demo", messages=["hello"], timeline=["intent"])

    store.save(snapshot)
    result = store.resume("demo")

    assert result.messages == ["hello"]
    assert result.timeline == ["intent"]


def test_redis_session_store_returns_empty_snapshot_when_missing() -> None:
    store = RedisSessionStore(redis_url="redis://localhost:6379/0", client=FakeRedisClient())
    result = store.resume("missing")
    assert result.session_id == "missing"


def test_postgres_session_store_round_trip_with_fake_connection() -> None:
    state: dict[str, dict] = {}
    store = PostgresSessionStore(
        database_url="postgresql://example",
        connection_factory=lambda: FakeConnection(state),
    )
    snapshot = SessionSnapshot(session_id="demo", messages=["hello"], timeline=["intent"])

    store.save(snapshot)
    result = store.resume("demo")

    assert result.messages == ["hello"]
    assert result.timeline == ["intent"]


def test_postgres_session_store_returns_empty_snapshot_when_missing() -> None:
    state: dict[str, dict] = {}
    store = PostgresSessionStore(
        database_url="postgresql://example",
        connection_factory=lambda: FakeConnection(state),
    )
    result = store.resume("missing")
    assert result.session_id == "missing"
