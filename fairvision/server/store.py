"""Every run and tool call, kept in PostgreSQL. No rows of user data are stored."""
from __future__ import annotations

import uuid

import psycopg
from psycopg.types.json import Jsonb

from fairvision.agent.runner import quota_day

TABLES = """
CREATE TABLE IF NOT EXISTS runs (
    id uuid PRIMARY KEY, created timestamptz NOT NULL DEFAULT now(), info jsonb NOT NULL,
    status text NOT NULL DEFAULT 'running', verdict text, explanation text);
CREATE TABLE IF NOT EXISTS calls (
    run_id uuid NOT NULL REFERENCES runs(id) ON DELETE CASCADE, seq bigserial PRIMARY KEY,
    created timestamptz NOT NULL DEFAULT now(), record jsonb NOT NULL);
CREATE TABLE IF NOT EXISTS checks (
    id uuid PRIMARY KEY, created timestamptz NOT NULL DEFAULT now(), doc jsonb NOT NULL);
CREATE TABLE IF NOT EXISTS hosted_checks (day date PRIMARY KEY, used integer NOT NULL);
"""


class PostgresRecorder:
    """Also keeps the finished checks."""

    def __init__(self, url: str) -> None:
        self.url = url
        self._execute(TABLES)

    def _execute(self, query: str, values: tuple = ()):
        with psycopg.connect(self.url, connect_timeout=5) as connection:
            cursor = connection.execute(query, values or None)
            return cursor.fetchall() if cursor.description else []

    def reserve_hosted(self, limit: int) -> bool:
        """Count one more check with a hosted model today, unless the limit is reached."""
        return limit > 0 and bool(self._execute(
            "INSERT INTO hosted_checks VALUES (%s, 1) ON CONFLICT (day) DO UPDATE SET used = hosted_checks.used + 1 "
            "WHERE hosted_checks.used < %s RETURNING used", (quota_day(), limit)))

    def start(self, info: dict) -> str:
        run_id = str(uuid.uuid4())
        self._execute("INSERT INTO runs (id, info) VALUES (%s, %s)", (run_id, Jsonb(info)))
        return run_id

    def call(self, run_id: str, record: dict) -> None:
        self._execute("INSERT INTO calls (run_id, record) VALUES (%s, %s)", (run_id, Jsonb(record)))

    def finish(self, run_id: str, status: str, verdict: str | None, explanation: str) -> None:
        self._execute("UPDATE runs SET status = %s, verdict = %s, explanation = %s WHERE id = %s",
                      (status, verdict, explanation, run_id))

    def read(self, run_id: str) -> dict:
        info, status, verdict, explanation = self._execute(
            "SELECT info, status, verdict, explanation FROM runs WHERE id = %s", (run_id,))[0]
        calls = self._execute("SELECT record FROM calls WHERE run_id = %s ORDER BY seq", (run_id,))
        return {"info": info, "status": status, "verdict": verdict, "explanation": explanation,
                "calls": [row[0] for row in calls]}

    def save(self, check_id: str, doc: dict) -> None:
        self._execute("INSERT INTO checks (id, doc) VALUES (%s, %s) ON CONFLICT (id) DO UPDATE SET doc = EXCLUDED.doc",
                      (check_id, Jsonb(doc)))

    def load(self, check_id: str) -> dict | None:
        try:
            uuid.UUID(check_id)
        except ValueError:
            return None
        rows = self._execute("SELECT doc FROM checks WHERE id = %s", (check_id,))
        return rows[0][0] if rows else None

    def all(self) -> list[tuple[str, dict]]:
        return [(str(i), d) for i, d in self._execute("SELECT id, doc FROM checks ORDER BY created DESC LIMIT 200")]

    def delete(self, check_id: str) -> None:
        self._execute("DELETE FROM checks WHERE id = %s", (check_id,))
