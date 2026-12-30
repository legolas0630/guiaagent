"""SQLite persistence for GuiaAgent sessions, messages, memories, and audit rows."""

from __future__ import annotations

import json
import re
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from .config import db_path
from .tools import execute_tool

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    input_text TEXT NOT NULL,
    locale TEXT NOT NULL DEFAULT 'es',
    status TEXT NOT NULL DEFAULT 'running',
    extraction TEXT,
    draft TEXT,
    extraction_at TEXT,
    draft_at TEXT,
    quote_options_at TEXT,
    followup_at TEXT,
    selected_quote TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS draft_revisions (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    draft TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS agent_pending_writes (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    tool_name TEXT NOT NULL,
    args TEXT NOT NULL,
    workspace_root TEXT NOT NULL,
    diff TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    result TEXT,
    created_at TEXT NOT NULL,
    decided_at TEXT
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

CREATE TABLE IF NOT EXISTS memory_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    key TEXT NOT NULL,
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

CREATE TABLE IF NOT EXISTS agents (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    slug TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL DEFAULT '',
    system_prompt TEXT NOT NULL DEFAULT '',
    model TEXT NOT NULL DEFAULT '',
    tools TEXT NOT NULL DEFAULT '[]',
    mcp_servers TEXT NOT NULL DEFAULT '[]',
    is_preset INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS mcp_servers (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    command TEXT,
    args TEXT,
    env TEXT,
    url TEXT,
    enabled INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS workflow_templates (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    prompt TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS clients (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    company TEXT NOT NULL DEFAULT '',
    email TEXT NOT NULL DEFAULT '',
    phone TEXT NOT NULL DEFAULT '',
    locale TEXT NOT NULL DEFAULT 'es',
    currency TEXT NOT NULL DEFAULT 'MXN',
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS snippets (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'general',
    locale TEXT NOT NULL DEFAULT 'es',
    body TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS time_entries (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    description TEXT NOT NULL,
    minutes INTEGER NOT NULL,
    billable INTEGER NOT NULL DEFAULT 1,
    entry_date TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS agent_runs (
    id TEXT PRIMARY KEY,
    agent_id TEXT NOT NULL,
    message TEXT NOT NULL,
    response TEXT,
    status TEXT NOT NULL,
    transcript TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS agent_steps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    step INTEGER NOT NULL,
    role TEXT NOT NULL,
    content TEXT,
    tool_name TEXT,
    tool_args TEXT,
    tool_result TEXT,
    created_at TEXT NOT NULL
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
        columns = {row[1] for row in conn.execute("PRAGMA table_info(sessions)").fetchall()}
        if "agent_id" not in columns:
            conn.execute("ALTER TABLE sessions ADD COLUMN agent_id TEXT")
        if "client_id" not in columns:
            conn.execute("ALTER TABLE sessions ADD COLUMN client_id TEXT")
        if "memories_used" not in columns:
            conn.execute("ALTER TABLE sessions ADD COLUMN memories_used TEXT")
        if "followup" not in columns:
            conn.execute("ALTER TABLE sessions ADD COLUMN followup TEXT")
        if "quote_options" not in columns:
            conn.execute("ALTER TABLE sessions ADD COLUMN quote_options TEXT")
        if "approved_at" not in columns:
            conn.execute("ALTER TABLE sessions ADD COLUMN approved_at TEXT")
        if "approval_note" not in columns:
            conn.execute("ALTER TABLE sessions ADD COLUMN approval_note TEXT")
        if "changes_note" not in columns:
            conn.execute("ALTER TABLE sessions ADD COLUMN changes_note TEXT")
        if "changes_requested_at" not in columns:
            conn.execute("ALTER TABLE sessions ADD COLUMN changes_requested_at TEXT")
        if "extraction_at" not in columns:
            conn.execute("ALTER TABLE sessions ADD COLUMN extraction_at TEXT")
        if "draft_at" not in columns:
            conn.execute("ALTER TABLE sessions ADD COLUMN draft_at TEXT")
        if "quote_options_at" not in columns:
            conn.execute("ALTER TABLE sessions ADD COLUMN quote_options_at TEXT")
        if "followup_at" not in columns:
            conn.execute("ALTER TABLE sessions ADD COLUMN followup_at TEXT")
        if "selected_quote" not in columns:
            conn.execute("ALTER TABLE sessions ADD COLUMN selected_quote TEXT")
        if "followup_sequence" not in columns:
            conn.execute("ALTER TABLE sessions ADD COLUMN followup_sequence TEXT")
        if "checklist" not in columns:
            conn.execute("ALTER TABLE sessions ADD COLUMN checklist TEXT")
        if "payment_schedule" not in columns:
            conn.execute("ALTER TABLE sessions ADD COLUMN payment_schedule TEXT")
        if "tags" not in columns:
            conn.execute("ALTER TABLE sessions ADD COLUMN tags TEXT")
        if "pinned" not in columns:
            conn.execute("ALTER TABLE sessions ADD COLUMN pinned INTEGER NOT NULL DEFAULT 0")
        if "change_orders" not in columns:
            conn.execute("ALTER TABLE sessions ADD COLUMN change_orders TEXT")
        write_columns = {
            row[1]
            for row in conn.execute(
                "PRAGMA table_info(agent_pending_writes)"
            ).fetchall()
        }
        if "decided_at" not in write_columns:
            conn.execute(
                "ALTER TABLE agent_pending_writes ADD COLUMN decided_at TEXT"
            )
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


def delete_session(session_id: str) -> bool:
    with get_conn() as conn:
        cursor = conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
    return cursor.rowcount > 0


def _coerce_mapping(value: Any) -> dict[str, Any] | None:
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return None
        return parsed if isinstance(parsed, dict) else None
    return None


def _json_mapping(value: Any) -> str | None:
    mapping = _coerce_mapping(value)
    return json.dumps(mapping, ensure_ascii=False) if mapping is not None else None


def import_session_backup(
    payload: dict[str, Any], replace: bool = False
) -> dict[str, Any]:
    session = _coerce_mapping(payload.get("session"))
    if not session:
        raise ValueError("Backup is missing a session.")
    draft = _coerce_mapping(session.get("draft"))
    if draft is None:
        raise ValueError("Backup session has no draft.")
    input_text = str(session.get("input_text") or "")
    revisions_payload = payload.get("draft_revisions") or []
    if not isinstance(revisions_payload, list):
        raise ValueError("Backup draft_revisions must be a list.")
    revisions = []
    for item in revisions_payload:
        revision = _coerce_mapping(item)
        if not revision or _coerce_mapping(revision.get("draft")) is None:
            raise ValueError("Backup contains an invalid draft revision.")
        revisions.append(revision)

    original_id = str(session.get("id") or "")
    if replace and original_id:
        if get_session(original_id):
            delete_session(original_id)
        session_id = original_id
    else:
        session_id = uuid.uuid4().hex
    now = _now()
    created_at = session.get("created_at") or now
    updated_at = session.get("updated_at") or created_at
    title = str(session.get("title") or "").strip() or (
        input_text.splitlines()[0][:80].strip() or "Restored work"
    )
    locale = session.get("locale") or "es"
    status = session.get("status") or "ready"
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO sessions (
                id, title, input_text, locale, status, agent_id, client_id, extraction, draft,
                extraction_at, draft_at, quote_options_at, followup_at, selected_quote,
                followup_sequence, checklist, payment_schedule, tags, pinned, change_orders,
                approved_at, approval_note, changes_note, changes_requested_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                title,
                input_text,
                locale,
                status,
                session.get("agent_id"),
                session.get("client_id"),
                _json_mapping(session.get("extraction")),
                json.dumps(draft, ensure_ascii=False),
                session.get("extraction_at"),
                session.get("draft_at"),
                session.get("quote_options_at"),
                session.get("followup_at"),
                _json_mapping(session.get("selected_quote")),
                _json_mapping(session.get("followup_sequence")),
                json.dumps(session.get("checklist"), ensure_ascii=False)
                if isinstance(session.get("checklist"), list)
                else None,
                _json_mapping(session.get("payment_schedule")),
                json.dumps(_normalize_tags(session.get("tags")), ensure_ascii=False),
                1 if session.get("pinned") else 0,
                json.dumps(session.get("change_orders"), ensure_ascii=False)
                if isinstance(session.get("change_orders"), list)
                else None,
                session.get("approved_at"),
                session.get("approval_note"),
                session.get("changes_note"),
                session.get("changes_requested_at"),
                created_at,
                updated_at,
            ),
        )
        conn.execute(
            "INSERT INTO messages (session_id, role, content, kind, created_at) "
            "VALUES (?, 'user', ?, 'user', ?)",
            (session_id, input_text, created_at),
        )
        for revision in revisions:
            conn.execute(
                "INSERT INTO draft_revisions (id, session_id, draft, created_at) "
                "VALUES (?, ?, ?, ?)",
                (
                    uuid.uuid4().hex,
                    session_id,
                    json.dumps(revision["draft"], ensure_ascii=False),
                    revision.get("created_at") or now,
                ),
            )
    return get_session(session_id)  # type: ignore[return-value]


def _normalize_tags(raw: Any) -> list[str]:
    if not isinstance(raw, list):
        return []
    seen: list[str] = []
    for item in raw:
        tag = str(item or "").strip().lower()[:40]
        if tag and tag not in seen:
            seen.append(tag)
        if len(seen) >= 20:
            break
    return seen


def _build_activity(session: dict[str, Any]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = [
        {"type": "created", "at": session.get("created_at"), "note": None}
    ]
    if session.get("extraction"):
        items.append(
            {
                "type": "extraction",
                "at": session.get("extraction_at") or session.get("created_at"),
                "note": None,
            }
        )
    if session.get("draft"):
        items.append(
            {
                "type": "draft",
                "at": session.get("draft_at") or session.get("created_at"),
                "note": None,
            }
        )
    if session.get("quote_options"):
        items.append(
            {
                "type": "quote_options",
                "at": session.get("quote_options_at") or session.get("updated_at"),
                "note": None,
            }
        )
    if session.get("followup"):
        items.append(
            {
                "type": "followup",
                "at": session.get("followup_at") or session.get("updated_at"),
                "note": None,
            }
        )
    if session.get("changes_requested_at"):
        items.append(
            {
                "type": "changes_requested",
                "at": session.get("changes_requested_at"),
                "note": session.get("changes_note"),
            }
        )
    if session.get("approved_at"):
        items.append(
            {
                "type": "approved",
                "at": session.get("approved_at"),
                "note": session.get("approval_note"),
            }
        )
    items.sort(key=lambda item: item.get("at") or "", reverse=True)
    return items


def _row_to_session(row: sqlite3.Row) -> dict[str, Any]:
    raw_checklist = (
        _json_or_none(row["checklist"]) if "checklist" in row.keys() else None
    )
    raw_tags = _json_or_none(row["tags"]) if "tags" in row.keys() else None
    raw_orders = (
        _json_or_none(row["change_orders"]) if "change_orders" in row.keys() else None
    )
    session = {
        "id": row["id"],
        "title": row["title"],
        "input_text": row["input_text"],
        "locale": row["locale"],
        "status": row["status"],
        "agent_id": row["agent_id"] if "agent_id" in row.keys() else None,
        "client_id": row["client_id"] if "client_id" in row.keys() else None,
        "extraction": _json_or_none(row["extraction"]),
        "draft": _json_or_none(row["draft"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "memories_used": _json_or_none(row["memories_used"])
        if "memories_used" in row.keys()
        else None,
        "followup": _json_or_none(row["followup"]) if "followup" in row.keys() else None,
        "quote_options": _json_or_none(row["quote_options"])
        if "quote_options" in row.keys()
        else None,
        "approved_at": row["approved_at"] if "approved_at" in row.keys() else None,
        "approval_note": row["approval_note"]
        if "approval_note" in row.keys()
        else None,
        "changes_note": row["changes_note"]
        if "changes_note" in row.keys()
        else None,
        "changes_requested_at": row["changes_requested_at"]
        if "changes_requested_at" in row.keys()
        else None,
        "extraction_at": row["extraction_at"] if "extraction_at" in row.keys() else None,
        "draft_at": row["draft_at"] if "draft_at" in row.keys() else None,
        "quote_options_at": row["quote_options_at"]
        if "quote_options_at" in row.keys()
        else None,
        "followup_at": row["followup_at"] if "followup_at" in row.keys() else None,
        "selected_quote": _json_or_none(row["selected_quote"])
        if "selected_quote" in row.keys()
        else None,
        "followup_sequence": _json_or_none(row["followup_sequence"])
        if "followup_sequence" in row.keys()
        else None,
        "checklist": raw_checklist if isinstance(raw_checklist, list) else [],
        "payment_schedule": _json_or_none(row["payment_schedule"])
        if "payment_schedule" in row.keys()
        else None,
        "tags": _normalize_tags(raw_tags),
        "pinned": bool(row["pinned"]) if "pinned" in row.keys() and row["pinned"] else False,
        "change_orders": raw_orders if isinstance(raw_orders, list) else [],
    }
    session["activity"] = _build_activity(session)
    return session


def create_session(
    input_text: str,
    locale: str = "es",
    agent_id: str | None = None,
    client_id: str | None = None,
) -> dict[str, Any]:
    session_id = uuid.uuid4().hex
    now = _now()
    title = input_text.splitlines()[0][:80].strip() or "Nuevo trabajo"
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO sessions (id, title, input_text, locale, status, agent_id, client_id, created_at, updated_at)
            VALUES (?, ?, ?, ?, 'running', ?, ?, ?, ?)
            """,
            (session_id, title, input_text, locale, agent_id, client_id, now, now),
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


def duplicate_session(session_id: str) -> dict[str, Any] | None:
    source = get_session(session_id)
    if not source:
        return None
    new_id = uuid.uuid4().hex
    now = _now()
    title = f"Copy of {source['title']}"[:80]
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO sessions (
                id, title, input_text, locale, status, agent_id, client_id, extraction, draft,
                extraction_at, draft_at, quote_options_at, followup_at, selected_quote,
                created_at, updated_at, approved_at, approval_note, changes_note,
                changes_requested_at, memories_used, quote_options, followup, followup_sequence,
                checklist, payment_schedule
            ) VALUES (?, ?, ?, ?, 'ready', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, NULL, NULL, NULL, ?, ?, ?, ?, ?, ?)
            """,
            (
                new_id,
                title,
                source["input_text"],
                source["locale"],
                source.get("agent_id"),
                source.get("client_id"),
                json.dumps(source.get("extraction"), ensure_ascii=False)
                if source.get("extraction") is not None
                else None,
                json.dumps(source.get("draft"), ensure_ascii=False)
                if source.get("draft") is not None
                else None,
                source.get("extraction_at"),
                source.get("draft_at"),
                source.get("quote_options_at"),
                source.get("followup_at"),
                json.dumps(source.get("selected_quote"), ensure_ascii=False)
                if source.get("selected_quote") is not None
                else None,
                now,
                now,
                json.dumps(source.get("memories_used"), ensure_ascii=False)
                if source.get("memories_used") is not None
                else None,
                json.dumps(source.get("quote_options"), ensure_ascii=False)
                if source.get("quote_options") is not None
                else None,
                json.dumps(source.get("followup"), ensure_ascii=False)
                if source.get("followup") is not None
                else None,
                json.dumps(source.get("followup_sequence"), ensure_ascii=False)
                if source.get("followup_sequence") is not None
                else None,
                json.dumps(source.get("checklist"), ensure_ascii=False)
                if source.get("checklist") is not None
                else None,
                json.dumps(source.get("payment_schedule"), ensure_ascii=False)
                if source.get("payment_schedule") is not None
                else None,
            ),
        )
        for revision in list_draft_revisions(session_id):
            conn.execute(
                "INSERT INTO draft_revisions (id, session_id, draft, created_at) "
                "VALUES (?, ?, ?, ?)",
                (
                    uuid.uuid4().hex,
                    new_id,
                    json.dumps(revision["draft"], ensure_ascii=False)
                    if revision.get("draft") is not None
                    else "null",
                    now,
                ),
            )
    return get_session(new_id)


def rename_session(session_id: str, title: str) -> dict[str, Any] | None:
    clean = title.strip()
    if not clean:
        raise ValueError("Title cannot be empty.")
    with get_conn() as conn:
        cursor = conn.execute(
            "UPDATE sessions SET title = ?, updated_at = ? WHERE id = ?",
            (clean[:120], _now(), session_id),
        )
        if cursor.rowcount == 0:
            return None
    return get_session(session_id)


def save_extraction(session_id: str, extraction: dict[str, Any]) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE sessions SET extraction = ?, extraction_at = ?, updated_at = ? "
            "WHERE id = ?",
            (
                json.dumps(extraction, ensure_ascii=False),
                _now(),
                _now(),
                session_id,
            ),
        )


def save_draft(session_id: str, draft: dict[str, Any]) -> None:
    with get_conn() as conn:
        existing = conn.execute(
            "SELECT draft FROM sessions WHERE id = ?", (session_id,)
        ).fetchone()
        if existing and existing["draft"]:
            conn.execute(
                "INSERT INTO draft_revisions (id, session_id, draft, created_at) "
                "VALUES (?, ?, ?, ?)",
                (uuid.uuid4().hex, session_id, existing["draft"], _now()),
            )
        conn.execute(
            "UPDATE sessions SET draft = ?, draft_at = ?, status = 'ready', "
            "updated_at = ? WHERE id = ?",
            (
                json.dumps(draft, ensure_ascii=False),
                _now(),
                _now(),
                session_id,
            ),
        )


def approve_draft(
    session_id: str, note: str = ""
) -> dict[str, Any] | None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE sessions SET status = 'approved', approved_at = ?, "
            "approval_note = ?, updated_at = ? WHERE id = ?",
            (_now(), note.strip(), _now(), session_id),
        )
    return get_session(session_id)


def request_changes(
    session_id: str, note: str = ""
) -> dict[str, Any] | None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE sessions SET status = 'changes_requested', changes_note = ?, "
            "changes_requested_at = ?, updated_at = ? WHERE id = ?",
            (note.strip(), _now(), _now(), session_id),
        )
    return get_session(session_id)


def list_draft_revisions(session_id: str) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, session_id, draft, created_at FROM draft_revisions "
            "WHERE session_id = ? ORDER BY created_at DESC LIMIT 50",
            (session_id,),
        ).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        try:
            item["draft"] = json.loads(item["draft"])
        except json.JSONDecodeError:
            item["draft"] = None
        result.append(item)
    return result


def restore_draft_revision(
    session_id: str, revision_id: str
) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT draft FROM draft_revisions WHERE id = ? AND session_id = ?",
            (revision_id, session_id),
        ).fetchone()
        if not row:
            return None
        conn.execute(
            "UPDATE sessions SET draft = ?, draft_at = ?, status = 'ready', "
            "updated_at = ? WHERE id = ?",
            (row["draft"], _now(), _now(), session_id),
        )
    return get_session(session_id)


def select_quote_option(
    session_id: str, option_index: int
) -> dict[str, Any] | None:
    session = get_session(session_id)
    if not session:
        return None
    options = (session.get("quote_options") or {}).get("options") or []
    if option_index < 0 or option_index >= len(options):
        return None
    selected = options[option_index]
    with get_conn() as conn:
        conn.execute(
            "UPDATE sessions SET selected_quote = ?, updated_at = ? WHERE id = ?",
            (json.dumps(selected, ensure_ascii=False), _now(), session_id),
        )
    return get_session(session_id)


def apply_quote_option(
    session_id: str, option_index: int
) -> dict[str, Any] | None:
    session = get_session(session_id)
    if not session:
        return None
    options = (session.get("quote_options") or {}).get("options") or []
    if option_index < 0 or option_index >= len(options):
        return None
    selected = options[option_index]
    draft = session.get("draft")
    if not draft:
        return None
    marker = "<!-- guia-agent-selected-quote -->"
    end_marker = "<!-- /guia-agent-selected-quote -->"
    section = [
            marker,
            "## Selected quote",
            "",
            f"Option: {selected.get('name', '—')}",
            f"Investment: {selected.get('investment', '—')}",
            f"Timeline: {selected.get('timeline', '—')}",
            "",
            f"Scope: {selected.get('scope', '—')}",
        ]
    steps = selected.get("next_steps") or []
    if steps:
        section.extend(["", "Next steps:", ""])
        section.extend(f"- {step}" for step in steps)
    section.append(end_marker)
    body = draft.get("body") or ""
    if marker in body:
        start = body.index(marker)
        end = body.find(end_marker, start)
        if end != -1:
            end += len(end_marker)
            body = body[:start] + "\n".join(section) + body[end:]
        else:
            body = body[:start] + "\n".join(section)
    else:
        body = body.rstrip() + "\n\n" + "\n".join(section)
    new_draft = {**draft, "body": body}
    with get_conn() as conn:
        conn.execute(
            "UPDATE sessions SET selected_quote = ?, draft = ?, draft_at = ?, "
            "status = 'ready', updated_at = ? WHERE id = ?",
            (
                json.dumps(selected, ensure_ascii=False),
                json.dumps(new_draft, ensure_ascii=False),
                _now(),
                _now(),
                session_id,
            ),
        )
    return get_session(session_id)


def add_message(session_id: str, role: str, content: str, kind: str = "text") -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO messages (session_id, role, content, kind, created_at) VALUES (?, ?, ?, ?, ?)",
            (session_id, role, content, kind, _now()),
        )


def update_session_meta(
    session_id: str,
    *,
    title: str | None = None,
    tags: list[str] | None = None,
    pinned: bool | None = None,
    client_id: str | None = None,
    update_client_id: bool = False,
) -> dict[str, Any] | None:
    updates: dict[str, Any] = {}
    if title is not None:
        cleaned = title.strip()
        if not cleaned:
            raise ValueError("Title cannot be empty.")
        updates["title"] = cleaned[:80]
    if tags is not None:
        updates["tags"] = json.dumps(_normalize_tags(tags), ensure_ascii=False)
    if pinned is not None:
        updates["pinned"] = 1 if pinned else 0
    if update_client_id:
        updates["client_id"] = (client_id or "").strip() or None
    if not updates:
        return get_session(session_id)
    updates["updated_at"] = _now()
    assignments = ", ".join(f"{key} = ?" for key in updates)
    with get_conn() as conn:
        cursor = conn.execute(
            f"UPDATE sessions SET {assignments} WHERE id = ?",
            (*updates.values(), session_id),
        )
    if cursor.rowcount == 0:
        return None
    return get_session(session_id)


def list_sessions(
    limit: int = 20,
    *,
    search: str | None = None,
    status: str | None = None,
    locale: str | None = None,
    client_id: str | None = None,
    tag: str | None = None,
    pinned: bool | None = None,
) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: list[Any] = []
    if status and status.strip():
        clauses.append("status = ?")
        params.append(status.strip())
    if locale and locale.strip():
        clauses.append("locale = ?")
        params.append(locale.strip().lower()[:2])
    if client_id and client_id.strip():
        clauses.append("client_id = ?")
        params.append(client_id.strip())
    if pinned is not None:
        clauses.append("pinned = ?")
        params.append(1 if pinned else 0)
    if search and search.strip():
        like = f"%{search.strip()}%"
        clauses.append("(title LIKE ? OR input_text LIKE ?)")
        params.extend([like, like])
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    fetch_limit = max(limit * 3, 200) if (tag and tag.strip()) else limit
    with get_conn() as conn:
        rows = conn.execute(
            f"""
            SELECT id, title, status, locale, client_id, tags, pinned, created_at,
                   substr(input_text, 1, 120) AS preview
            FROM sessions
            {where}
            ORDER BY pinned DESC, created_at DESC
            LIMIT ?
            """,
            (*params, fetch_limit),
        ).fetchall()
    items: list[dict[str, Any]] = []
    wanted_tag = tag.strip().lower() if tag and tag.strip() else ""
    for row in rows:
        item = dict(row)
        item["tags"] = _normalize_tags(_json_or_none(item.get("tags")))
        item["pinned"] = bool(item.get("pinned"))
        if wanted_tag and wanted_tag not in item["tags"]:
            continue
        items.append(item)
        if len(items) >= limit:
            break
    return items


def list_snippets(
    *,
    category: str | None = None,
    locale: str | None = None,
    search: str | None = None,
) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: list[Any] = []
    if category and category.strip():
        clauses.append("category = ?")
        params.append(category.strip().lower())
    if locale and locale.strip():
        clauses.append("locale = ?")
        params.append(locale.strip().lower()[:2])
    if search and search.strip():
        like = f"%{search.strip()}%"
        clauses.append("(title LIKE ? OR body LIKE ? OR category LIKE ?)")
        params.extend([like, like, like])
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with get_conn() as conn:
        rows = conn.execute(
            f"SELECT * FROM snippets {where} ORDER BY category COLLATE NOCASE, title COLLATE NOCASE",
            params,
        ).fetchall()
    return [dict(row) for row in rows]


def get_snippet(snippet_id: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM snippets WHERE id = ?", (snippet_id,)).fetchone()
    return dict(row) if row else None


def create_snippet(
    *,
    title: str,
    body: str,
    category: str = "general",
    locale: str = "es",
    snippet_id: str | None = None,
) -> dict[str, Any]:
    clean_title = title.strip()
    clean_body = body.strip()
    if not clean_title:
        raise ValueError("Snippet title cannot be empty.")
    if not clean_body:
        raise ValueError("Snippet body cannot be empty.")
    sid = (snippet_id or "").strip() or uuid.uuid4().hex
    now = _now()
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO snippets (id, title, category, locale, body, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                sid,
                clean_title[:120],
                (category or "general").strip().lower()[:40] or "general",
                (locale or "es").strip().lower()[:5],
                clean_body[:4000],
                now,
                now,
            ),
        )
    return get_snippet(sid)  # type: ignore[return-value]


def update_snippet(snippet_id: str, **fields: Any) -> dict[str, Any] | None:
    allowed = {"title", "category", "locale", "body"}
    updates: dict[str, Any] = {}
    for key, value in fields.items():
        if key not in allowed or value is None:
            continue
        text = str(value).strip()
        if key in {"title", "body"} and not text:
            raise ValueError(f"Snippet {key} cannot be empty.")
        if key == "category":
            updates[key] = text.lower()[:40] or "general"
        elif key == "locale":
            updates[key] = text.lower()[:5]
        elif key == "title":
            updates[key] = text[:120]
        else:
            updates[key] = text[:4000]
    if not updates:
        return get_snippet(snippet_id)
    updates["updated_at"] = _now()
    assignments = ", ".join(f"{key} = ?" for key in updates)
    with get_conn() as conn:
        cursor = conn.execute(
            f"UPDATE snippets SET {assignments} WHERE id = ?",
            (*updates.values(), snippet_id),
        )
    if cursor.rowcount == 0:
        return None
    return get_snippet(snippet_id)


def delete_snippet(snippet_id: str) -> bool:
    with get_conn() as conn:
        cursor = conn.execute("DELETE FROM snippets WHERE id = ?", (snippet_id,))
    return cursor.rowcount > 0


def list_clients(search: str | None = None) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: list[Any] = []
    if search and search.strip():
        like = f"%{search.strip()}%"
        clauses.append("(c.name LIKE ? OR c.company LIKE ? OR c.email LIKE ? OR c.notes LIKE ?)")
        params.extend([like, like, like, like])
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with get_conn() as conn:
        rows = conn.execute(
            f"""
            SELECT c.*,
              (SELECT COUNT(*) FROM sessions s WHERE s.client_id = c.id) AS session_count
            FROM clients c
            {where}
            ORDER BY c.name COLLATE NOCASE ASC
            """,
            params,
        ).fetchall()
    return [dict(row) for row in rows]


def get_client(client_id: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT c.*,
              (SELECT COUNT(*) FROM sessions s WHERE s.client_id = c.id) AS session_count
            FROM clients c
            WHERE c.id = ?
            """,
            (client_id,),
        ).fetchone()
    return dict(row) if row else None


def create_client(
    *,
    name: str,
    company: str = "",
    email: str = "",
    phone: str = "",
    locale: str = "es",
    currency: str = "MXN",
    notes: str = "",
    client_id: str | None = None,
) -> dict[str, Any]:
    clean_name = name.strip()
    if not clean_name:
        raise ValueError("Client name cannot be empty.")
    cid = (client_id or "").strip() or uuid.uuid4().hex
    now = _now()
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO clients (id, name, company, email, phone, locale, currency, notes, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                cid,
                clean_name[:120],
                company.strip()[:120],
                email.strip()[:160],
                phone.strip()[:60],
                (locale or "es").strip().lower()[:5],
                (currency or "MXN").strip().upper()[:10],
                notes.strip()[:2000],
                now,
                now,
            ),
        )
    return get_client(cid)  # type: ignore[return-value]


def update_client(client_id: str, **fields: Any) -> dict[str, Any] | None:
    allowed = {"name", "company", "email", "phone", "locale", "currency", "notes"}
    updates: dict[str, Any] = {}
    for key, value in fields.items():
        if key not in allowed or value is None:
            continue
        text = str(value).strip()
        if key == "name":
            if not text:
                raise ValueError("Client name cannot be empty.")
            updates[key] = text[:120]
        elif key == "currency":
            updates[key] = text.upper()[:10]
        elif key == "locale":
            updates[key] = text.lower()[:5]
        else:
            updates[key] = text[:2000]
    if not updates:
        return get_client(client_id)
    updates["updated_at"] = _now()
    assignments = ", ".join(f"{key} = ?" for key in updates)
    with get_conn() as conn:
        cursor = conn.execute(
            f"UPDATE clients SET {assignments} WHERE id = ?",
            (*updates.values(), client_id),
        )
    if cursor.rowcount == 0:
        return None
    return get_client(client_id)


def delete_client(client_id: str) -> bool:
    with get_conn() as conn:
        conn.execute("UPDATE sessions SET client_id = NULL WHERE client_id = ?", (client_id,))
        cursor = conn.execute("DELETE FROM clients WHERE id = ?", (client_id,))
    return cursor.rowcount > 0


def add_memory(key: str, value: str) -> None:
    with get_conn() as conn:
        existing = conn.execute(
            "SELECT value FROM memories WHERE key = ?", (key,)
        ).fetchone()
        if existing and existing["value"] != value:
            conn.execute(
                "INSERT INTO memory_versions (key, value, created_at) VALUES (?, ?, ?)",
                (key, existing["value"], _now()),
            )
        conn.execute(
            """
            INSERT INTO memories (key, value, created_at) VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """,
            (key, value, _now()),
        )


def update_memory(key: str, value: str) -> bool:
    with get_conn() as conn:
        existing = conn.execute(
            "SELECT value FROM memories WHERE key = ?", (key,)
        ).fetchone()
        if not existing:
            return False
        if existing["value"] != value:
            conn.execute(
                "INSERT INTO memory_versions (key, value, created_at) VALUES (?, ?, ?)",
                (key, existing["value"], _now()),
            )
        conn.execute(
            "UPDATE memories SET value = ? WHERE key = ?",
            (value, key),
        )
    return True


def list_memory_versions(key: str) -> list[dict[str, str]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, value, created_at FROM memory_versions WHERE key = ? ORDER BY id DESC",
            (key,),
        ).fetchall()
    return [
        {"id": str(row["id"]), "value": row["value"], "created_at": row["created_at"]}
        for row in rows
    ]


def delete_memory(key: str) -> bool:
    with get_conn() as conn:
        cursor = conn.execute("DELETE FROM memories WHERE key = ?", (key,))
        conn.execute("DELETE FROM memory_versions WHERE key = ?", (key,))
    return cursor.rowcount > 0


def set_session_memories(session_id: str, memories: list[dict[str, str]]) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE sessions SET memories_used = ?, updated_at = ? WHERE id = ?",
            (json.dumps(memories, ensure_ascii=False), _now(), session_id),
        )


def save_followup(session_id: str, followup: dict[str, Any]) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE sessions SET followup = ?, followup_at = ?, updated_at = ? "
            "WHERE id = ?",
            (json.dumps(followup, ensure_ascii=False), _now(), _now(), session_id),
        )


def save_followup_sequence(session_id: str, sequence: dict[str, Any]) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE sessions SET followup_sequence = ?, updated_at = ? WHERE id = ?",
            (json.dumps(sequence, ensure_ascii=False), _now(), session_id),
        )


def save_checklist(session_id: str, items: list[dict[str, Any]]) -> None:
    cleaned: list[dict[str, Any]] = []
    for idx, raw in enumerate(items):
        if not isinstance(raw, dict):
            continue
        text = str(raw.get("text") or "").strip()
        if not text:
            continue
        cleaned.append(
            {
                "id": str(raw.get("id") or f"item-{idx + 1}"),
                "text": text[:300],
                "kind": str(raw.get("kind") or "task"),
                "done": bool(raw.get("done")),
            }
        )
    with get_conn() as conn:
        conn.execute(
            "UPDATE sessions SET checklist = ?, updated_at = ? WHERE id = ?",
            (json.dumps(cleaned, ensure_ascii=False), _now(), session_id),
        )


def save_payment_schedule(session_id: str, schedule: dict[str, Any]) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE sessions SET payment_schedule = ?, updated_at = ? WHERE id = ?",
            (json.dumps(schedule, ensure_ascii=False), _now(), session_id),
        )


def save_change_orders(session_id: str, orders: list[dict[str, Any]]) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE sessions SET change_orders = ?, updated_at = ? WHERE id = ?",
            (json.dumps(orders, ensure_ascii=False), _now(), session_id),
        )


def save_quote_options(session_id: str, options: dict[str, Any]) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE sessions SET quote_options = ?, quote_options_at = ?, "
            "updated_at = ? WHERE id = ?",
            (json.dumps(options, ensure_ascii=False), _now(), _now(), session_id),
        )


def list_memories() -> list[dict[str, str]]:
    with get_conn() as conn:
        rows = conn.execute("SELECT key, value FROM memories ORDER BY key").fetchall()
    return [{"key": row["key"], "value": row["value"]} for row in rows]


def _template_row(row: sqlite3.Row) -> dict[str, Any]:
    try:
        prompt = json.loads(row["prompt"] or "{}")
    except json.JSONDecodeError:
        prompt = {}
    return {
        "id": row["id"],
        "name": row["name"],
        "description": row["description"],
        "prompt": prompt if isinstance(prompt, dict) else {},
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "source": "saved",
    }


def list_workflow_templates() -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM workflow_templates ORDER BY name COLLATE NOCASE"
        ).fetchall()
    return [_template_row(row) for row in rows]


def get_workflow_template(template_id: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM workflow_templates WHERE id = ?", (template_id,)
        ).fetchone()
    return _template_row(row) if row else None


def create_workflow_template(
    template_id: str,
    name: str,
    description: str,
    prompt: dict[str, str],
) -> dict[str, Any]:
    now = _now()
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO workflow_templates
                (id, name, description, prompt, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                template_id,
                name,
                description,
                json.dumps(prompt, ensure_ascii=False),
                now,
                now,
            ),
        )
    return get_workflow_template(template_id)


def update_workflow_template(
    template_id: str, **fields: Any
) -> dict[str, Any] | None:
    allowed = {"name", "description", "prompt"}
    updates = {key: value for key, value in fields.items() if key in allowed}
    if not updates:
        return get_workflow_template(template_id)
    if "prompt" in updates:
        updates["prompt"] = json.dumps(updates["prompt"], ensure_ascii=False)
    updates["updated_at"] = _now()
    assignments = ", ".join(f"{key} = ?" for key in updates)
    with get_conn() as conn:
        cursor = conn.execute(
            f"UPDATE workflow_templates SET {assignments} WHERE id = ?",
            (*updates.values(), template_id),
        )
    if cursor.rowcount == 0:
        return None
    return get_workflow_template(template_id)


def delete_workflow_template(template_id: str) -> bool:
    with get_conn() as conn:
        cursor = conn.execute(
            "DELETE FROM workflow_templates WHERE id = ?", (template_id,)
        )
    return cursor.rowcount > 0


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


def _json_array(value: str | None) -> list[str]:
    if not value:
        return []
    try:
        data = json.loads(value)
    except json.JSONDecodeError:
        return []
    return data if isinstance(data, list) else []


def _agent_row(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "slug": row["slug"],
        "description": row["description"],
        "system_prompt": row["system_prompt"],
        "model": row["model"],
        "tools": _json_array(row["tools"]),
        "mcp_servers": _json_array(row["mcp_servers"]),
        "is_preset": bool(row["is_preset"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def list_agents() -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM agents ORDER BY is_preset DESC, name COLLATE NOCASE"
        ).fetchall()
    return [_agent_row(row) for row in rows]


def get_agent_by_slug(slug: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM agents WHERE slug = ?", (slug,)).fetchone()
    return _agent_row(row) if row else None


def get_agent(agent_id: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM agents WHERE id = ?", (agent_id,)).fetchone()
    return _agent_row(row) if row else None


def create_agent(
    *,
    name: str,
    slug: str,
    description: str = "",
    system_prompt: str = "",
    model: str = "",
    tools: list[str] | None = None,
    mcp_servers: list[str] | None = None,
    is_preset: bool = False,
) -> dict[str, Any]:
    agent_id = uuid.uuid4().hex
    now = _now()
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO agents
                (id, name, slug, description, system_prompt, model, tools, mcp_servers, is_preset, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                agent_id,
                name,
                slug,
                description,
                system_prompt,
                model,
                json.dumps(tools or []),
                json.dumps(mcp_servers or []),
                1 if is_preset else 0,
                now,
                now,
            ),
        )
    return get_agent(agent_id)  # type: ignore[return-value]


def update_agent(agent_id: str, **fields: Any) -> dict[str, Any] | None:
    allowed = {
        "name",
        "slug",
        "description",
        "system_prompt",
        "model",
        "tools",
        "mcp_servers",
    }
    updates = {key: value for key, value in fields.items() if key in allowed}
    if not updates:
        return get_agent(agent_id)
    if "tools" in updates:
        updates["tools"] = json.dumps(updates["tools"])
    if "mcp_servers" in updates:
        updates["mcp_servers"] = json.dumps(updates["mcp_servers"])
    updates["updated_at"] = _now()
    assignments = ", ".join(f"{key} = ?" for key in updates)
    with get_conn() as conn:
        conn.execute(
            f"UPDATE agents SET {assignments} WHERE id = ?",
            (*updates.values(), agent_id),
        )
    return get_agent(agent_id)


def delete_agent(agent_id: str) -> bool:
    with get_conn() as conn:
        row = conn.execute("SELECT is_preset FROM agents WHERE id = ?", (agent_id,)).fetchone()
        if not row or row["is_preset"]:
            return False
        conn.execute("DELETE FROM agents WHERE id = ?", (agent_id,))
    return True


def list_mcp_servers() -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM mcp_servers ORDER BY name COLLATE NOCASE").fetchall()
    result = []
    for row in rows:
        item = dict(row)
        item["args"] = _json_array(item.get("args"))
        item["env"] = _json_array(item.get("env")) if False else _json_object(item.get("env"))
        item["enabled"] = bool(item["enabled"])
        result.append(item)
    return result


def _json_object(value: str | None) -> dict[str, str]:
    if not value:
        return {}
    try:
        data = json.loads(value)
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def get_mcp_server(server_id: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM mcp_servers WHERE id = ?", (server_id,)).fetchone()
    if not row:
        return None
    item = dict(row)
    item["args"] = _json_array(item.get("args"))
    item["env"] = _json_object(item.get("env"))
    item["enabled"] = bool(item["enabled"])
    return item


def create_mcp_server(
    *,
    name: str,
    command: str | None = None,
    args: list[str] | None = None,
    env: dict[str, str] | None = None,
    url: str | None = None,
    enabled: bool = True,
) -> dict[str, Any]:
    server_id = uuid.uuid4().hex
    now = _now()
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO mcp_servers
                (id, name, command, args, env, url, enabled, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                server_id,
                name,
                command,
                json.dumps(args or []),
                json.dumps(env or {}),
                url,
                1 if enabled else 0,
                now,
                now,
            ),
        )
    return get_mcp_server(server_id)  # type: ignore[return-value]


def update_mcp_server(server_id: str, **fields: Any) -> dict[str, Any] | None:
    allowed = {"name", "command", "args", "env", "url", "enabled"}
    updates = {key: value for key, value in fields.items() if key in allowed}
    if not updates:
        return get_mcp_server(server_id)
    if "args" in updates:
        updates["args"] = json.dumps(updates["args"])
    if "env" in updates:
        updates["env"] = json.dumps(updates["env"])
    if "enabled" in updates:
        updates["enabled"] = 1 if updates["enabled"] else 0
    updates["updated_at"] = _now()
    assignments = ", ".join(f"{key} = ?" for key in updates)
    with get_conn() as conn:
        conn.execute(
            f"UPDATE mcp_servers SET {assignments} WHERE id = ?",
            (*updates.values(), server_id),
        )
    return get_mcp_server(server_id)


def delete_mcp_server(server_id: str) -> bool:
    with get_conn() as conn:
        cursor = conn.execute("DELETE FROM mcp_servers WHERE id = ?", (server_id,))
    return cursor.rowcount > 0


def create_agent_run(agent_id: str, message: str) -> str:
    run_id = uuid.uuid4().hex
    now = _now()
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO agent_runs (id, agent_id, message, status, transcript, created_at, updated_at)
            VALUES (?, ?, ?, 'running', '[]', ?, ?)
            """,
            (run_id, agent_id, message, now, now),
        )
    return run_id


def finish_agent_run(
    run_id: str,
    *,
    response: str,
    transcript: list[dict[str, Any]],
    status: str = "completed",
) -> dict[str, Any] | None:
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE agent_runs
            SET response = ?, transcript = ?, status = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                response,
                json.dumps(transcript, ensure_ascii=False),
                status,
                _now(),
                run_id,
            ),
        )
    return get_agent_run(run_id)


def add_agent_step(
    run_id: str,
    step: int,
    *,
    role: str,
    content: str | None = None,
    tool_name: str | None = None,
    tool_args: dict[str, Any] | None = None,
    tool_result: Any = None,
) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO agent_steps
                (run_id, step, role, content, tool_name, tool_args, tool_result, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                step,
                role,
                content,
                tool_name,
                json.dumps(tool_args, ensure_ascii=False) if tool_args is not None else None,
                json.dumps(tool_result, ensure_ascii=False) if tool_result is not None else None,
                _now(),
            ),
        )


def list_agent_runs(agent_id: str | None = None) -> list[dict[str, Any]]:
    with get_conn() as conn:
        if agent_id:
            rows = conn.execute(
                """
                SELECT r.*,
                  (SELECT COUNT(*) FROM agent_steps s WHERE s.run_id = r.id) AS step_count,
                  (SELECT COUNT(*) FROM agent_steps s
                   WHERE s.run_id = r.id AND s.tool_name IS NOT NULL AND s.tool_name != '') AS tool_count
                FROM agent_runs r
                WHERE r.agent_id = ?
                ORDER BY r.created_at DESC LIMIT 50
                """,
                (agent_id,),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT r.*,
                  (SELECT COUNT(*) FROM agent_steps s WHERE s.run_id = r.id) AS step_count,
                  (SELECT COUNT(*) FROM agent_steps s
                   WHERE s.run_id = r.id AND s.tool_name IS NOT NULL AND s.tool_name != '') AS tool_count
                FROM agent_runs r
                ORDER BY r.created_at DESC LIMIT 50
                """
            ).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        item["transcript"] = _json_array(item.get("transcript"))
        item["step_count"] = item.get("step_count") or 0
        item["tool_count"] = item.get("tool_count") or 0
        result.append(item)
    return result


def _pending_row(row: sqlite3.Row) -> dict[str, Any]:
    item = dict(row)
    for key in ("args", "result"):
        value = item.get(key)
        if value:
            try:
                item[key] = json.loads(value)
            except json.JSONDecodeError:
                pass
    return item


def list_pending_writes(run_id: str) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM agent_pending_writes WHERE run_id = ? "
            "ORDER BY created_at ASC",
            (run_id,),
        ).fetchall()
    return [_pending_row(row) for row in rows]


def get_pending_write(write_id: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM agent_pending_writes WHERE id = ?", (write_id,)
        ).fetchone()
    return _pending_row(row) if row else None


def list_write_decisions(
    limit: int = 100,
    *,
    decision: str | None = None,
    tool: str | None = None,
    search: str | None = None,
) -> list[dict[str, Any]]:
    clauses = ["w.status IN ('approved', 'rejected')"]
    params: list[Any] = []
    if decision in ("approved", "rejected"):
        clauses.append("w.status = ?")
        params.append(decision)
    if tool and tool.strip():
        clauses.append("w.tool_name = ?")
        params.append(tool.strip())
    where = " AND ".join(clauses)
    with get_conn() as conn:
        rows = conn.execute(
            f"""
            SELECT w.*,
              r.message AS run_message,
              r.status AS run_status
            FROM agent_pending_writes w
            LEFT JOIN agent_runs r ON r.id = w.run_id
            WHERE {where}
            ORDER BY COALESCE(w.decided_at, w.created_at) DESC
            LIMIT ?
            """,
            (*params, limit if not search else max(limit * 4, 500)),
        ).fetchall()
    items = [_pending_row(row) for row in rows]
    query = (search or "").strip().lower()
    if query:
        filtered: list[dict[str, Any]] = []
        for item in items:
            haystack = " ".join(
                [
                    str(item.get("tool_name") or ""),
                    str(item.get("run_message") or ""),
                    json.dumps(item.get("args") or {}, ensure_ascii=False),
                    json.dumps(item.get("result") or {}, ensure_ascii=False),
                ]
            ).lower()
            if query in haystack:
                filtered.append(item)
                if len(filtered) >= limit:
                    break
        return filtered
    return items[:limit]


def stage_pending_write(
    run_id: str,
    tool_name: str,
    args: dict[str, Any],
    workspace_root: str,
    diff: str,
) -> dict[str, Any]:
    write_id = uuid.uuid4().hex
    now = _now()
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO agent_pending_writes "
            "(id, run_id, tool_name, args, workspace_root, diff, status, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)",
            (
                write_id,
                run_id,
                tool_name,
                json.dumps(args, ensure_ascii=False),
                workspace_root,
                diff,
                now,
            ),
        )
    return get_pending_write(write_id)  # type: ignore[return-value]


def resolve_pending_write(
    run_id: str, write_id: str, action: str, reason: str | None = None
) -> dict[str, Any] | None:
    pending = get_pending_write(write_id)
    if not pending or pending["run_id"] != run_id or pending["status"] != "pending":
        return None
    if action == "approve":
        result = execute_tool(
            pending["tool_name"],
            pending["args"],
            workspace_root=pending["workspace_root"],
            approved=True,
        )
    else:
        message = (reason or "").strip() or "Write rejected."
        result = {"ok": False, "error": message}
    with get_conn() as conn:
        conn.execute(
            "UPDATE agent_pending_writes SET status = ?, result = ?, decided_at = ? "
            "WHERE id = ?",
            (
                "approved" if action == "approve" else "rejected",
                json.dumps(result, ensure_ascii=False),
                _now(),
                write_id,
            ),
        )
        conn.execute(
            "UPDATE agent_steps SET content = ?, tool_result = ? "
            "WHERE id = (SELECT id FROM agent_steps "
            "WHERE run_id = ? AND tool_name = ? AND tool_args = ? "
            "ORDER BY id DESC LIMIT 1)",
            (
                json.dumps(result, ensure_ascii=False),
                json.dumps(result, ensure_ascii=False),
                run_id,
                pending["tool_name"],
                json.dumps(pending["args"], ensure_ascii=False),
            ),
        )
    return get_pending_write(write_id)


def resolve_all_pending_writes(
    run_id: str, action: str, reason: str | None = None
) -> list[dict[str, Any]]:
    resolved: list[dict[str, Any]] = []
    for item in list_pending_writes(run_id):
        if item["status"] != "pending":
            continue
        updated = resolve_pending_write(run_id, item["id"], action, reason=reason)
        if updated:
            resolved.append(updated)
    return resolved


def get_agent_run(run_id: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT r.*,
              (SELECT COUNT(*) FROM agent_steps s WHERE s.run_id = r.id) AS step_count,
              (SELECT COUNT(*) FROM agent_steps s
               WHERE s.run_id = r.id AND s.tool_name IS NOT NULL AND s.tool_name != '') AS tool_count
            FROM agent_runs r WHERE r.id = ?
            """,
            (run_id,),
        ).fetchone()
    if not row:
        return None
    item = dict(row)
    item["transcript"] = _json_array(item.get("transcript"))
    item["step_count"] = item.get("step_count") or 0
    item["tool_count"] = item.get("tool_count") or 0
    with get_conn() as conn:
        steps = conn.execute(
            "SELECT * FROM agent_steps WHERE run_id = ? ORDER BY step ASC",
            (run_id,),
        ).fetchall()
    item["steps"] = []
    for row in steps:
        step = dict(row)
        for key in ("tool_args", "tool_result"):
            value = step.get(key)
            if value:
                try:
                    step[key] = json.loads(value)
                except json.JSONDecodeError:
                    pass
        item["steps"].append(step)
    item["pending_writes"] = list_pending_writes(run_id)
    return item


def _parse_money_amount(text: str) -> float | None:
    raw = str(text or "").strip()
    if not raw:
        return None
    # Handle dot-thousands with optional comma-decimal (e.g. "R$ 12.000" or "12.000,50")
    dot_thousands = re.search(r"\b\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?\b", raw)
    if dot_thousands:
        token = dot_thousands.group(0).replace(".", "").replace(",", ".")
        try:
            return float(token)
        except ValueError:
            pass
    match = re.search(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?", raw)
    if not match:
        return None
    try:
        return float(match.group(0).replace(",", ""))
    except ValueError:
        return None


def _detect_currency(text: str, locale: str = "es", fallback: str = "") -> str:
    upper = str(text or "").upper()
    if "MXN" in upper or "MEXICANO" in upper:
        return "MXN"
    if "COP" in upper:
        return "COP"
    if "ARS" in upper:
        return "ARS"
    if "CLP" in upper:
        return "CLP"
    if "PEN" in upper or "SOLES" in upper or "S/" in upper:
        return "PEN"
    if "BRL" in upper or "REAIS" in upper or "R$" in upper:
        return "BRL"
    if "USD" in upper or "DÓLAR" in upper or "DOLAR" in upper:
        return "USD"
    if fallback:
        return fallback.upper()
    low = (locale or "es").lower()
    if low.startswith("pt"):
        return "BRL"
    if low.startswith("en"):
        return "USD"
    return "MXN"


def get_analytics() -> dict[str, Any]:
    """Compute local-only pipeline analytics across sessions, clients, templates, and write audit."""

    with get_conn() as conn:
        session_rows = conn.execute(
            "SELECT status, locale, extraction, draft, selected_quote FROM sessions"
        ).fetchall()
        clients_count = conn.execute("SELECT COUNT(*) FROM clients").fetchone()[0]
        memories_count = conn.execute("SELECT COUNT(*) FROM memories").fetchone()[0]
        custom_templates_count = conn.execute(
            "SELECT COUNT(*) FROM workflow_templates"
        ).fetchone()[0]
        agent_runs_count = conn.execute("SELECT COUNT(*) FROM agent_runs").fetchone()[0]
        write_rows = conn.execute(
            "SELECT status, COUNT(*) AS cnt FROM agent_pending_writes "
            "WHERE status IN ('approved', 'rejected') GROUP BY status"
        ).fetchall()
        time_row = conn.execute(
            "SELECT COALESCE(SUM(minutes), 0) AS total_min, "
            "COALESCE(SUM(CASE WHEN billable != 0 THEN minutes ELSE 0 END), 0) AS billable_min "
            "FROM time_entries"
        ).fetchone()

    total = len(session_rows)
    status_counts = {"ready": 0, "approved": 0, "changes_requested": 0}
    by_locale = {"es": 0, "pt": 0, "en": 0}
    pipeline_by_currency: dict[str, float] = {}
    template_counts: dict[str, dict[str, Any]] = {}

    for row in session_rows:
        st = row["status"]
        if st in status_counts:
            status_counts[st] += 1
        loc = (row["locale"] or "es").lower()[:2]
        if loc in by_locale:
            by_locale[loc] += 1

        extraction = _json_or_none(row["extraction"]) or {}
        draft = _json_or_none(row["draft"]) or {}
        selected_quote = _json_or_none(row["selected_quote"]) or {}
        draft_quote = draft.get("quote") if isinstance(draft.get("quote"), dict) else {}

        raw_amount = (
            selected_quote.get("investment")
            or draft_quote.get("amount")
            or extraction.get("budget")
            or ""
        )
        amount = _parse_money_amount(str(raw_amount))
        if amount is not None and amount > 0:
            currency = _detect_currency(
                str(raw_amount),
                locale=loc,
                fallback=str(draft_quote.get("currency") or ""),
            )
            pipeline_by_currency[currency] = round(
                pipeline_by_currency.get(currency, 0.0) + amount, 2
            )

        tpl = extraction.get("template") or draft.get("template")
        if isinstance(tpl, dict) and tpl.get("id"):
            tid = str(tpl["id"])
            entry = template_counts.setdefault(
                tid, {"id": tid, "name": str(tpl.get("name") or tid), "count": 0}
            )
            entry["count"] += 1

    # Convert whole-number floats to ints for cleaner display
    clean_pipeline: dict[str, int | float] = {
        cur: int(val) if float(val).is_integer() else val
        for cur, val in sorted(pipeline_by_currency.items())
    }

    top_templates = sorted(
        template_counts.values(), key=lambda item: (-item["count"], item["id"])
    )[:5]

    write_decisions = {"approved": 0, "rejected": 0}
    for row in write_rows:
        write_decisions[row["status"]] = int(row["cnt"])

    total_minutes = int(time_row["total_min"] or 0) if time_row else 0
    billable_minutes = int(time_row["billable_min"] or 0) if time_row else 0

    approval_rate = round((status_counts["approved"] / total) * 100, 1) if total else 0.0
    return {
        "sessions": {
            "total": total,
            "ready": status_counts["ready"],
            "approved": status_counts["approved"],
            "changes_requested": status_counts["changes_requested"],
            "approval_rate": approval_rate,
        },
        "pipeline_by_currency": clean_pipeline,
        "by_locale": by_locale,
        "top_templates": top_templates,
        "counts": {
            "clients": int(clients_count),
            "memories": int(memories_count),
            "custom_templates": int(custom_templates_count),
            "agent_runs": int(agent_runs_count),
        },
        "write_decisions": write_decisions,
        "time_tracked": {
            "total_minutes": total_minutes,
            "billable_minutes": billable_minutes,
            "total_hours": round(total_minutes / 60.0, 2),
        },
    }


def list_time_entries(session_id: str) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM time_entries WHERE session_id = ? ORDER BY created_at DESC, id DESC",
            (session_id,),
        ).fetchall()
    return [
        {
            "id": row["id"],
            "session_id": row["session_id"],
            "description": row["description"],
            "minutes": int(row["minutes"]),
            "billable": bool(row["billable"]),
            "entry_date": row["entry_date"],
            "created_at": row["created_at"],
        }
        for row in rows
    ]


def add_time_entry(
    session_id: str,
    *,
    description: str,
    minutes: int,
    billable: bool = True,
    entry_date: str | None = None,
) -> dict[str, Any]:
    clean_desc = description.strip()
    if not clean_desc:
        raise ValueError("Time entry description cannot be empty.")
    if not isinstance(minutes, int) or minutes <= 0 or minutes > 24 * 60:
        raise ValueError("Minutes must be between 1 and 1440.")
    entry_id = uuid.uuid4().hex
    now = _now()
    day = (entry_date or "").strip()[:10] or now[:10]
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO time_entries (id, session_id, description, minutes, billable, entry_date, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (entry_id, session_id, clean_desc[:240], minutes, 1 if billable else 0, day, now),
        )
    return {
        "id": entry_id,
        "session_id": session_id,
        "description": clean_desc[:240],
        "minutes": minutes,
        "billable": bool(billable),
        "entry_date": day,
        "created_at": now,
    }


def delete_time_entry(session_id: str, entry_id: str) -> bool:
    with get_conn() as conn:
        cursor = conn.execute(
            "DELETE FROM time_entries WHERE id = ? AND session_id = ?",
            (entry_id, session_id),
        )
    return cursor.rowcount > 0


def get_session_time_summary(session_id: str) -> dict[str, Any] | None:
    session = get_session(session_id)
    if not session:
        return None
    entries = list_time_entries(session_id)
    total_minutes = sum(item["minutes"] for item in entries)
    billable_minutes = sum(item["minutes"] for item in entries if item["billable"])
    total_hours = round(total_minutes / 60.0, 2)

    extraction = session.get("extraction") or {}
    draft = session.get("draft") or {}
    selected_quote = session.get("selected_quote") or {}
    draft_quote = draft.get("quote") if isinstance(draft.get("quote"), dict) else {}
    raw_amount = (
        selected_quote.get("investment")
        or draft_quote.get("amount")
        or extraction.get("budget")
        or ""
    )
    budget = _parse_money_amount(str(raw_amount))
    currency = _detect_currency(
        str(raw_amount),
        locale=str(session.get("locale") or "es"),
        fallback=str(draft_quote.get("currency") or ""),
    )
    clean_budget: int | float | None = None
    if budget is not None and budget > 0:
        clean_budget = int(budget) if float(budget).is_integer() else round(budget, 2)
    effective_rate = (
        round(budget / (billable_minutes / 60.0), 2)
        if (budget is not None and budget > 0 and billable_minutes > 0)
        else None
    )
    return {
        "entries": entries,
        "total_minutes": total_minutes,
        "billable_minutes": billable_minutes,
        "total_hours": total_hours,
        "estimated_budget": clean_budget,
        "currency": currency,
        "effective_hourly_rate": effective_rate,
    }