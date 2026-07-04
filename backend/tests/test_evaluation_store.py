from app.agent.evaluation_store import EvaluationStore, PostgresEvaluationStore
from app.schemas import EvaluationSummary


class FakePostgresCursor:
    def __init__(self, state: list[dict]) -> None:
        self.state = state
        self.last_row: dict | None = None
        self.rows: list[dict] = []

    def __enter__(self) -> "FakePostgresCursor":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None

    def execute(self, query: str, params=None) -> None:
        if "INSERT INTO agent_evaluations" in query:
            session_id, timestamp, payload = params
            self.state.append(
                {
                    "id": len(self.state) + 1,
                    "session_id": session_id,
                    "timestamp": timestamp,
                    "payload": payload,
                }
            )
        elif "SELECT id, payload" in query:
            session_id = params[0]
            matches = [row for row in self.state if row["session_id"] == session_id]
            self.last_row = (
                {"id": matches[-1]["id"], "payload": matches[-1]["payload"]} if matches else None
            )
        elif "UPDATE agent_evaluations" in query:
            payload, record_id = params
            for row in self.state:
                if row["id"] == record_id:
                    row["payload"] = payload
                    break
        elif "SELECT payload" in query:
            limit = params[0]
            self.rows = [{"payload": row["payload"]} for row in list(reversed(self.state))[:limit]]

    def fetchone(self):
        return self.last_row

    def fetchall(self):
        return self.rows


class FakePostgresConnection:
    def __init__(self, state: list[dict]) -> None:
        self.state = state

    def __enter__(self) -> "FakePostgresConnection":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None

    def cursor(self) -> FakePostgresCursor:
        return FakePostgresCursor(self.state)

    def commit(self) -> None:
        return None


def build_summary(rate: float = 1.0) -> EvaluationSummary:
    return EvaluationSummary(
        task_completion_rate=rate,
        completed_tasks=1,
        total_tasks=1,
        tool_successes=1,
        tool_failures=0,
        tool_selection_accuracy=1.0,
        trace_steps=4,
    )


def test_evaluation_store_persists_and_reloads_records(tmp_path) -> None:
    path = tmp_path / "evaluations.jsonl"
    store = EvaluationStore(str(path), max_records=3)

    first = store.add("session-a", build_summary(1.0))
    second = store.add("session-b", build_summary(0.5))

    reloaded = EvaluationStore(str(path), max_records=3)

    assert [record.session_id for record in reloaded.list()] == ["session-a", "session-b"]
    assert reloaded.list()[0].timestamp == first.timestamp
    assert reloaded.list()[1].summary == second.summary


def test_evaluation_store_keeps_recent_records_only(tmp_path) -> None:
    path = tmp_path / "evaluations.jsonl"
    store = EvaluationStore(str(path), max_records=2)

    store.add("session-a", build_summary())
    store.add("session-b", build_summary())
    store.add("session-c", build_summary())

    assert [record.session_id for record in store.list()] == ["session-b", "session-c"]
    assert [record.session_id for record in EvaluationStore(str(path), max_records=2).list()] == [
        "session-b",
        "session-c",
    ]


def test_evaluation_store_scores_latest_session_record(tmp_path) -> None:
    path = tmp_path / "evaluations.jsonl"
    store = EvaluationStore(str(path), max_records=5)

    store.add("session-a", build_summary())
    store.add("session-b", build_summary())
    scored = store.score_latest("session-a", 4, "useful")

    assert scored is not None
    assert scored.human_score == 4
    assert scored.human_note == "useful"
    reloaded = EvaluationStore(str(path), max_records=5)
    assert reloaded.list()[0].human_score == 4
    assert reloaded.list()[1].human_score is None


def test_postgres_evaluation_store_round_trip_with_fake_connection(tmp_path) -> None:
    state: list[dict] = []
    store = PostgresEvaluationStore(
        database_url="postgresql://example",
        max_records=5,
        connection_factory=lambda: FakePostgresConnection(state),
        fallback_store=EvaluationStore(str(tmp_path / "fallback.jsonl")),
    )

    first = store.add("session-a", build_summary(1.0))
    second = store.add("session-b", build_summary(0.5))

    records = store.list()

    assert len(state) == 2
    assert [record.session_id for record in records] == ["session-a", "session-b"]
    assert records[0].timestamp == first.timestamp
    assert records[1].summary == second.summary


def test_postgres_evaluation_store_scores_latest_session_record(tmp_path) -> None:
    state: list[dict] = []
    store = PostgresEvaluationStore(
        database_url="postgresql://example",
        max_records=5,
        connection_factory=lambda: FakePostgresConnection(state),
        fallback_store=EvaluationStore(str(tmp_path / "fallback.jsonl")),
    )

    store.add("session-a", build_summary())
    store.add("session-a", build_summary(0.5))
    scored = store.score_latest("session-a", 3, "needs more detail")

    assert scored is not None
    assert scored.human_score == 3
    assert scored.human_note == "needs more detail"
    records = store.list()
    assert records[0].human_score is None
    assert records[1].human_score == 3


def test_postgres_evaluation_store_falls_back_when_connection_fails(tmp_path) -> None:
    fallback = EvaluationStore(str(tmp_path / "fallback.jsonl"))
    store = PostgresEvaluationStore(
        database_url="postgresql://example",
        connection_factory=lambda: (_ for _ in ()).throw(RuntimeError("database unavailable")),
        fallback_store=fallback,
    )

    store.add("session-a", build_summary())
    scored = store.score_latest("session-a", 5, "great")

    assert scored is not None
    assert store.list()[0].session_id == "session-a"
    assert store.list()[0].human_score == 5
