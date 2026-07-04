from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Protocol

from app.config import settings
from app.schemas import SessionSnapshot

try:
    from redis import Redis
    from redis.exceptions import RedisError
except ImportError:  # pragma: no cover
    Redis = None  # type: ignore[assignment]
    RedisError = Exception  # type: ignore[assignment]

try:
    import psycopg
    from psycopg.rows import dict_row
except ImportError:  # pragma: no cover
    psycopg = None  # type: ignore[assignment]
    dict_row = None  # type: ignore[assignment]


class SessionStore(Protocol):
    def resume(self, session_id: str) -> SessionSnapshot: ...

    def save(self, snapshot: SessionSnapshot) -> SessionSnapshot: ...


class MemorySessionStore:
    def __init__(self) -> None:
        self._store: dict[str, SessionSnapshot] = {}

    def resume(self, session_id: str) -> SessionSnapshot:
        return self._store.get(session_id, SessionSnapshot(session_id=session_id))

    def save(self, snapshot: SessionSnapshot) -> SessionSnapshot:
        self._store[snapshot.session_id] = snapshot
        return snapshot


@dataclass
class RedisSessionStore:
    redis_url: str
    prefix: str = "lifehelper:session:"
    client: Any | None = None
    fallback_store: MemorySessionStore = field(default_factory=MemorySessionStore)

    def __post_init__(self) -> None:
        if self.client is None and Redis is not None:
            self.client = Redis.from_url(self.redis_url, decode_responses=True)

    def _key(self, session_id: str) -> str:
        return f"{self.prefix}{session_id}"

    def resume(self, session_id: str) -> SessionSnapshot:
        if self.client is None:
            return self.fallback_store.resume(session_id)

        try:
            payload = self.client.get(self._key(session_id))
            if not payload:
                return SessionSnapshot(session_id=session_id)
            return SessionSnapshot.model_validate(json.loads(payload))
        except (RedisError, ValueError, TypeError):
            return self.fallback_store.resume(session_id)

    def save(self, snapshot: SessionSnapshot) -> SessionSnapshot:
        if self.client is None:
            return self.fallback_store.save(snapshot)

        try:
            self.client.set(self._key(snapshot.session_id), snapshot.model_dump_json())
            return snapshot
        except RedisError:
            return self.fallback_store.save(snapshot)


@dataclass
class PostgresSessionStore:
    database_url: str
    connection_factory: Any | None = None
    fallback_store: MemorySessionStore = field(default_factory=MemorySessionStore)

    def __post_init__(self) -> None:
        if self.connection_factory is None and psycopg is not None:
            self.connection_factory = lambda: psycopg.connect(self.database_url, row_factory=dict_row)

    def resume(self, session_id: str) -> SessionSnapshot:
        if self.connection_factory is None:
            return self.fallback_store.resume(session_id)

        try:
            with self.connection_factory() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT payload FROM agent_sessions WHERE session_id = %s",
                        (session_id,),
                    )
                    row = cur.fetchone()
            if not row:
                return SessionSnapshot(session_id=session_id)
            payload = row["payload"] if isinstance(row, dict) else row[0]
            return SessionSnapshot.model_validate(payload if isinstance(payload, dict) else json.loads(payload))
        except Exception:
            return self.fallback_store.resume(session_id)

    def save(self, snapshot: SessionSnapshot) -> SessionSnapshot:
        if self.connection_factory is None:
            return self.fallback_store.save(snapshot)

        payload = snapshot.model_dump()
        try:
            with self.connection_factory() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        CREATE TABLE IF NOT EXISTS agent_sessions (
                            session_id TEXT PRIMARY KEY,
                            payload JSONB NOT NULL
                        )
                        """
                    )
                    cur.execute(
                        """
                        INSERT INTO agent_sessions (session_id, payload)
                        VALUES (%s, %s)
                        ON CONFLICT (session_id)
                        DO UPDATE SET payload = EXCLUDED.payload
                        """,
                        (snapshot.session_id, json.dumps(payload)),
                    )
                conn.commit()
            return snapshot
        except Exception:
            return self.fallback_store.save(snapshot)


def build_session_store() -> SessionStore:
    if settings.session_backend == "redis" and settings.redis_url:
        return RedisSessionStore(redis_url=settings.redis_url)

    if settings.session_backend == "postgres" and settings.database_url:
        return PostgresSessionStore(database_url=settings.database_url)

    return MemorySessionStore()


class SessionManager:
    def __init__(self, store: SessionStore | None = None) -> None:
        self.store = store or build_session_store()

    def resume(self, session_id: str) -> SessionSnapshot:
        return self.store.resume(session_id)

    def save(self, snapshot: SessionSnapshot) -> SessionSnapshot:
        return self.store.save(snapshot)
