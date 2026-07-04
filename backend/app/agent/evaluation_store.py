from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

from app.config import settings
from app.schemas import EvaluationRecord, EvaluationSummary

try:
    import psycopg
    from psycopg.rows import dict_row
except ImportError:  # pragma: no cover
    psycopg = None  # type: ignore[assignment]
    dict_row = None  # type: ignore[assignment]


class EvaluationStoreProtocol(Protocol):
    def add(self, session_id: str, summary: EvaluationSummary) -> EvaluationRecord: ...

    def score_latest(self, session_id: str, score: int, note: str = "") -> EvaluationRecord | None: ...

    def list(self) -> list[EvaluationRecord]: ...


@dataclass
class EvaluationStore:
    path: str
    max_records: int = 50
    _records: list[EvaluationRecord] = field(default_factory=list)

    def __post_init__(self) -> None:
        self._load()

    def _path(self) -> Path:
        return Path(self.path)

    def _load(self) -> None:
        file_path = self._path()
        if not file_path.exists():
            return

        try:
            loaded: list[EvaluationRecord] = []
            for raw_line in file_path.read_text(encoding="utf-8").splitlines():
                if not raw_line.strip():
                    continue
                loaded.append(EvaluationRecord.model_validate_json(raw_line))
            self._records = loaded[-self.max_records :]
        except Exception:
            self._records = []

    def _persist(self) -> None:
        file_path = self._path()
        file_path.parent.mkdir(parents=True, exist_ok=True)
        payload = "\n".join(record.model_dump_json() for record in self._records)
        file_path.write_text(payload, encoding="utf-8")

    def add(self, session_id: str, summary: EvaluationSummary) -> EvaluationRecord:
        record = EvaluationRecord(
            session_id=session_id,
            timestamp=datetime.now(timezone.utc).isoformat(),
            summary=summary,
        )
        self._records.append(record)
        self._records = self._records[-self.max_records :]
        try:
            self._persist()
        except Exception:
            pass
        return record

    def score_latest(self, session_id: str, score: int, note: str = "") -> EvaluationRecord | None:
        for index in range(len(self._records) - 1, -1, -1):
            record = self._records[index]
            if record.session_id != session_id:
                continue
            updated = record.model_copy(update={"human_score": score, "human_note": note})
            self._records[index] = updated
            try:
                self._persist()
            except Exception:
                pass
            return updated
        return None

    def list(self) -> list[EvaluationRecord]:
        return list(self._records)


@dataclass
class PostgresEvaluationStore:
    database_url: str
    max_records: int = 50
    connection_factory: Any | None = None
    fallback_store: EvaluationStore = field(
        default_factory=lambda: EvaluationStore(settings.evaluation_store_path)
    )

    def __post_init__(self) -> None:
        if self.connection_factory is None and psycopg is not None:
            self.connection_factory = lambda: psycopg.connect(self.database_url, row_factory=dict_row)

    def _ensure_table(self, cur: Any) -> None:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS agent_evaluations (
                id BIGSERIAL PRIMARY KEY,
                session_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                payload JSONB NOT NULL
            )
            """
        )

    def add(self, session_id: str, summary: EvaluationSummary) -> EvaluationRecord:
        record = EvaluationRecord(
            session_id=session_id,
            timestamp=datetime.now(timezone.utc).isoformat(),
            summary=summary,
        )
        if self.connection_factory is None:
            return self.fallback_store.add(session_id, summary)

        try:
            with self.connection_factory() as conn:
                with conn.cursor() as cur:
                    self._ensure_table(cur)
                    cur.execute(
                        """
                        INSERT INTO agent_evaluations (session_id, timestamp, payload)
                        VALUES (%s, %s, %s)
                        """,
                        (record.session_id, record.timestamp, json.dumps(record.model_dump())),
                    )
                conn.commit()
            return record
        except Exception:
            return self.fallback_store.add(session_id, summary)

    def score_latest(self, session_id: str, score: int, note: str = "") -> EvaluationRecord | None:
        if self.connection_factory is None:
            return self.fallback_store.score_latest(session_id, score, note)

        try:
            with self.connection_factory() as conn:
                with conn.cursor() as cur:
                    self._ensure_table(cur)
                    cur.execute(
                        """
                        SELECT id, payload
                        FROM agent_evaluations
                        WHERE session_id = %s
                        ORDER BY id DESC
                        LIMIT 1
                        """,
                        (session_id,),
                    )
                    row = cur.fetchone()
                    if not row:
                        return None
                    record_id = row["id"] if isinstance(row, dict) else row[0]
                    payload = row["payload"] if isinstance(row, dict) else row[1]
                    record = EvaluationRecord.model_validate(
                        payload if isinstance(payload, dict) else json.loads(payload)
                    )
                    updated = record.model_copy(update={"human_score": score, "human_note": note})
                    cur.execute(
                        """
                        UPDATE agent_evaluations
                        SET payload = %s
                        WHERE id = %s
                        """,
                        (json.dumps(updated.model_dump()), record_id),
                    )
                conn.commit()
            return updated
        except Exception:
            return self.fallback_store.score_latest(session_id, score, note)

    def list(self) -> list[EvaluationRecord]:
        if self.connection_factory is None:
            return self.fallback_store.list()

        try:
            with self.connection_factory() as conn:
                with conn.cursor() as cur:
                    self._ensure_table(cur)
                    cur.execute(
                        """
                        SELECT payload
                        FROM agent_evaluations
                        ORDER BY id DESC
                        LIMIT %s
                        """,
                        (self.max_records,),
                    )
                    rows = cur.fetchall()
            records = []
            for row in reversed(rows):
                payload = row["payload"] if isinstance(row, dict) else row[0]
                records.append(
                    EvaluationRecord.model_validate(
                        payload if isinstance(payload, dict) else json.loads(payload)
                    )
                )
            return records
        except Exception:
            return self.fallback_store.list()


def build_evaluation_store() -> EvaluationStoreProtocol:
    if settings.evaluation_store_backend == "postgres" and settings.database_url:
        return PostgresEvaluationStore(database_url=settings.database_url)

    return EvaluationStore(settings.evaluation_store_path)
