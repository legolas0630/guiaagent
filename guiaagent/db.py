"""SQLite persistence for GuiaAgent sessions, messages, memories, and audit rows."""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from .config import db_path

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    input_text TEXT NOT NULL,
    locale TEXT NOT NULL DEFAULT 'es',
    status TEXT NOT NULL DEFAULT 'running',
    extraction TEXT,
    draft TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'text',
    created_at TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS memories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    key TEXT NOT NULL UNIQUE,
    value TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tool_calls (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT,
    name TEXT NOT NULL,
    args TEXT,
    result TEXT,
    error TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS approvals (
    id TEXT PRIMARY KEY,
    session_id TEXT,
    action TEXT NOT NULL,
    payload TEXT,
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TEXT NOT NULL,
    decided_at TEXT
);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def init_db() -> None:
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    init_db()
    conn = sqlite3.connect(db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def _json_or_none(value: str | None) -> Any:
    if not value:
        return None
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return None


def _row_to_session(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "title": row["title"],
        "input_text": row["input_text"],
        "locale": row["locale"],
        "status": row["status"],
        "extraction": _json_or_none(row["extraction"]),
        "draft": _json_or_none(row["draft"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def create_session(input_text: str, locale: str = "es") -> dict[str, Any]:
    session_id = uuid.uuid4().hex
    now = _now()
    title = input_text.splitlines()[0][:80].strip() or "Nuevo trabajo"
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO sessions (id, title, input_text, locale, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, 'running', ?, ?)
            """,
            (session_id, title, input_text, locale, now, now),
        )
        conn.execute(
            "INSERT INTO messages (session_id, role, content, kind, created_at) VALUES (?, ?, ?, 'user', ?)",
            (session_id, "user", input_text, now),
        )
    return get_session(session_id)  # type: ignore[return-value]


def get_session(session_id: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
    return _row_to_session(row) if row else None


def set_status(session_id: str, status: str) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE sessions SET status = ?, updated_at = ? WHERE id = ?",
            (status, _now(), session_id),
        )


def save_extraction(session_id: str, extraction: dict[str, Any]) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE sessions SET extraction = ?, updated_at = ? WHERE id = ?",
            (json.dumps(extraction, ensure_ascii=False), _now(), session_id),
        )


def save_draft(session_id: str, draft: dict[str, Any]) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE sessions SET draft = ?, status = 'ready', updated_at = ? WHERE id = ?",
            (json.dumps(draft, ensure_ascii=False), _now(), session_id),
        )


def approve_draft(session_id: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE sessions SET status = 'approved', updated_at = ? WHERE id = ?",
            (_now(), session_id),
        )
    return get_session(session_id)


def add_message(session_id: str, role: str, content: str, kind: str = "text") -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO messages (session_id, role, content, kind, created_at) VALUES (?, ?, ?, ?, ?)",
            (session_id, role, content, kind, _now()),
        )


def list_sessions(limit: int = 20) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT id, title, status, created_at, substr(input_text, 1, 120) AS preview
            FROM sessions
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def add_memory(key: str, value: str) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO memories (key, value, created_at) VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """,
            (key, value, _now()),
        )


def list_memories() -> list[dict[str, str]]:
    with get_conn() as conn:
        rows = conn.execute("SELECT key, value FROM memories ORDER BY key").fetchall()
    return [{"key": row["key"], "value": row["value"]} for row in rows]


def log_tool_call(
    session_id: str | None,
    name: str,
    args: dict[str, Any],
    result: Any = None,
    error: str | None = None,
) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO tool_calls (session_id, name, args, result, error, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                name,
                json.dumps(args, ensure_ascii=False),
                json.dumps(result, ensure_ascii=False) if result is not None else None,
                error,
                _now(),
            ),
        )


def create_approval(session_id: str | None, action: str, payload: dict[str, Any]) -> dict[str, Any]:
    approval_id = uuid.uuid4().hex
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO approvals (id, session_id, action, payload, status, created_at)
            VALUES (?, ?, ?, ?, 'pending', ?)
            """,
            (approval_id, session_id, action, json.dumps(payload, ensure_ascii=False), _now()),
        )
    return {"id": approval_id, "session_id": session_id, "action": action, "status": "pending"}


def decide_approval(approval_id: str, decision: str) -> dict[str, Any] | None:
    status = "approved" if decision == "approve" else "rejected"
    with get_conn() as conn:
        conn.execute(
            "UPDATE approvals SET status = ?, decided_at = ? WHERE id = ?",
            (status, _now(), approval_id),
        )
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM approvals WHERE id = ?", (approval_id,)).fetchone()
    return dict(row) if row else None