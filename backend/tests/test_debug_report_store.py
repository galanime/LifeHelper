from app.agent.debug_report_store import DebugReportStore, PostgresDebugReportStore
from app.schemas import DebugReportResponse


class FakePostgresCursor:
    def __init__(self, state: dict[str, dict]) -> None:
        self.state = state
        self.last_row: dict | None = None

    def __enter__(self) -> "FakePostgresCursor":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None

    def execute(self, query: str, params=None) -> None:
        if "INSERT INTO agent_debug_reports" in query:
            session_id, payload = params
            self.state[session_id] = payload
        elif "SELECT payload" in query:
            session_id = params[0]
            payload = self.state.get(session_id)
            self.last_row = {"payload": payload} if payload else None

    def fetchone(self):
        return self.last_row


class FakePostgresConnection:
    def __init__(self, state: dict[str, dict]) -> None:
        self.state = state

    def __enter__(self) -> "FakePostgresConnection":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None

    def cursor(self) -> FakePostgresCursor:
        return FakePostgresCursor(self.state)

    def commit(self) -> None:
        return None


def test_debug_report_store_persists_and_reloads_reports(tmp_path) -> None:
    path = tmp_path / "debug_reports.jsonl"
    store = DebugReportStore(str(path), max_records=3)

    store.save(DebugReportResponse(session_id="session-a", markdown="# Report A"))
    store.save(DebugReportResponse(session_id="session-b", markdown="# Report B"))

    reloaded = DebugReportStore(str(path), max_records=3)

    assert reloaded.get("session-a").markdown == "# Report A"
    assert reloaded.get("session-b").markdown == "# Report B"


def test_debug_report_store_keeps_recent_reports_only(tmp_path) -> None:
    path = tmp_path / "debug_reports.jsonl"
    store = DebugReportStore(str(path), max_records=2)

    store.save(DebugReportResponse(session_id="session-a", markdown="# Report A"))
    store.save(DebugReportResponse(session_id="session-b", markdown="# Report B"))
    store.save(DebugReportResponse(session_id="session-c", markdown="# Report C"))

    reloaded = DebugReportStore(str(path), max_records=2)

    assert reloaded.get("session-a") is None
    assert reloaded.get("session-b").markdown == "# Report B"
    assert reloaded.get("session-c").markdown == "# Report C"


def test_postgres_debug_report_store_round_trip_with_fake_connection(tmp_path) -> None:
    state: dict[str, dict] = {}
    store = PostgresDebugReportStore(
        database_url="postgresql://example",
        connection_factory=lambda: FakePostgresConnection(state),
        fallback_store=DebugReportStore(str(tmp_path / "fallback.jsonl")),
    )

    report = DebugReportResponse(session_id="session-a", markdown="# Report A")
    store.save(report)

    reloaded = store.get("session-a")

    assert reloaded is not None
    assert reloaded.markdown == "# Report A"


def test_postgres_debug_report_store_falls_back_when_connection_fails(tmp_path) -> None:
    fallback = DebugReportStore(str(tmp_path / "fallback.jsonl"))
    store = PostgresDebugReportStore(
        database_url="postgresql://example",
        connection_factory=lambda: (_ for _ in ()).throw(RuntimeError("database unavailable")),
        fallback_store=fallback,
    )

    report = DebugReportResponse(session_id="session-a", markdown="# Report A")
    stored = store.save(report)

    assert stored.session_id == "session-a"
    assert store.get("session-a").markdown == "# Report A"
