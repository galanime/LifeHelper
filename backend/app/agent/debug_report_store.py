from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from app.config import settings
from app.schemas import DebugReportResponse

try:
    import psycopg
    from psycopg.rows import dict_row
except ImportError:  # pragma: no cover
    psycopg = None  # type: ignore[assignment]
    dict_row = None  # type: ignore[assignment]


class DebugReportStoreProtocol(Protocol):
    def save(self, report: DebugReportResponse) -> DebugReportResponse: ...

    def get(self, session_id: str) -> DebugReportResponse | None: ...


@dataclass
class DebugReportStore:
    path: str
    max_records: int = 100
    _records: dict[str, DebugReportResponse] = field(default_factory=dict, init=False)

    def __post_init__(self) -> None:
        self._load()

    def _load(self) -> None:
        report_path = Path(self.path)
        if not report_path.exists():
            return

        for line in report_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                report = DebugReportResponse.model_validate_json(line)
            except ValueError:
                continue
            self._records[report.session_id] = report

        self._trim()

    def _trim(self) -> None:
        while len(self._records) > self.max_records:
            oldest_key = next(iter(self._records))
            self._records.pop(oldest_key, None)

    def _persist(self) -> None:
        report_path = Path(self.path)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        lines = [report.model_dump_json() for report in self._records.values()]
        report_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")

    def save(self, report: DebugReportResponse) -> DebugReportResponse:
        self._records[report.session_id] = report
        self._trim()
        self._persist()
        return report

    def get(self, session_id: str) -> DebugReportResponse | None:
        return self._records.get(session_id)


@dataclass
class PostgresDebugReportStore:
    database_url: str
    connection_factory: Any | None = None
    fallback_store: DebugReportStore = field(
        default_factory=lambda: DebugReportStore(settings.debug_report_store_path)
    )

    def __post_init__(self) -> None:
        if self.connection_factory is None and psycopg is not None:
            self.connection_factory = lambda: psycopg.connect(self.database_url, row_factory=dict_row)

    def _ensure_table(self, cur: Any) -> None:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS agent_debug_reports (
                session_id TEXT PRIMARY KEY,
                payload JSONB NOT NULL
            )
            """
        )

    def save(self, report: DebugReportResponse) -> DebugReportResponse:
        if self.connection_factory is None:
            return self.fallback_store.save(report)

        try:
            with self.connection_factory() as conn:
                with conn.cursor() as cur:
                    self._ensure_table(cur)
                    cur.execute(
                        """
                        INSERT INTO agent_debug_reports (session_id, payload)
                        VALUES (%s, %s)
                        ON CONFLICT (session_id)
                        DO UPDATE SET payload = EXCLUDED.payload
                        """,
                        (report.session_id, json.dumps(report.model_dump())),
                    )
                conn.commit()
            return report
        except Exception:
            return self.fallback_store.save(report)

    def get(self, session_id: str) -> DebugReportResponse | None:
        if self.connection_factory is None:
            return self.fallback_store.get(session_id)

        try:
            with self.connection_factory() as conn:
                with conn.cursor() as cur:
                    self._ensure_table(cur)
                    cur.execute(
                        """
                        SELECT payload
                        FROM agent_debug_reports
                        WHERE session_id = %s
                        """,
                        (session_id,),
                    )
                    row = cur.fetchone()
            if not row:
                return None
            payload = row["payload"] if isinstance(row, dict) else row[0]
            return DebugReportResponse.model_validate(
                payload if isinstance(payload, dict) else json.loads(payload)
            )
        except Exception:
            return self.fallback_store.get(session_id)


def build_debug_report_store() -> DebugReportStoreProtocol:
    if settings.debug_report_store_backend == "postgres" and settings.database_url:
        return PostgresDebugReportStore(database_url=settings.database_url)

    return DebugReportStore(settings.debug_report_store_path)
