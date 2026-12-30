"""Workspace health diagnostics (doctor) and formula-safe CSV export helpers."""

from __future__ import annotations

import csv
import io
import os
from pathlib import Path
from typing import Any

from . import db
from .config import db_path, load_settings, public_settings

REQUIRED_TABLES = {
    "sessions",
    "draft_revisions",
    "messages",
    "memories",
    "workflow_templates",
    "clients",
    "snippets",
    "time_entries",
    "agents",
    "agent_runs",
    "agent_pending_writes",
}


def _web_dir_path() -> Path | None:
    packaged = Path(__file__).resolve().parent / "web"
    if (packaged / "index.html").is_file():
        return packaged
    source = Path(__file__).resolve().parent.parent / "web"
    if (source / "index.html").is_file():
        return source
    return None


def run_diagnostics() -> dict[str, Any]:
    """Run read-only/safe local workspace health checks."""

    checks: list[dict[str, str]] = []
    database = db_path()
    home = database.parent

    # 1. Data directory writable
    try:
        home.mkdir(parents=True, exist_ok=True)
        writable = os.access(home, os.W_OK)
        checks.append(
            {
                "id": "data_dir_writable",
                "status": "ok" if writable else "fail",
                "detail": str(home),
            }
        )
    except OSError as exc:
        checks.append({"id": "data_dir_writable", "status": "fail", "detail": str(exc)})

    # 2. SQLite integrity & schema tables
    db.init_db()
    try:
        with db.get_conn() as conn:
            integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
            tables = {
                row[0]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
        checks.append(
            {
                "id": "sqlite_integrity",
                "status": "ok" if str(integrity).lower() == "ok" else "fail",
                "detail": f"{database} ({integrity})",
            }
        )
        missing = sorted(REQUIRED_TABLES - tables)
        checks.append(
            {
                "id": "schema_tables",
                "status": "ok" if not missing else "fail",
                "detail": "all required tables present"
                if not missing
                else f"missing: {', '.join(missing)}",
            }
        )
    except Exception as exc:
        checks.append({"id": "sqlite_integrity", "status": "fail", "detail": str(exc)})
        checks.append({"id": "schema_tables", "status": "fail", "detail": str(exc)})

    # 3. Web assets
    web_dir = _web_dir_path()
    checks.append(
        {
            "id": "web_assets",
            "status": "ok" if web_dir else "fail",
            "detail": str(web_dir) if web_dir else "web/index.html not found",
        }
    )

    settings = public_settings(load_settings())
    analytics = db.get_analytics()
    db_size = database.stat().st_size if database.exists() else 0

    return {
        "ok": all(item["status"] == "ok" for item in checks),
        "checks": checks,
        "summary": {
            "data_dir": str(home),
            "db_path": str(database),
            "db_size_bytes": db_size,
            "profile": settings["mode"],
            "mock": settings["mock"],
            "locale": settings["locale"],
            "sessions": analytics["sessions"]["total"],
            "clients": analytics["counts"]["clients"],
        },
    }


def _csv_safe(value: Any) -> str:
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text


def export_sessions_csv() -> str:
    """Export all sessions as a formula-safe UTF-8 CSV string."""

    db.init_db()
    clients = {c["id"]: c for c in db.list_clients()}
    summaries = db.list_sessions(limit=1000)

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "id",
            "title",
            "client",
            "status",
            "locale",
            "budget",
            "currency",
            "hours_logged",
            "tags",
            "pinned",
            "created_at",
            "approved_at",
        ]
    )
    for item in summaries:
        session = db.get_session(item["id"])
        if not session:
            continue
        extraction = session.get("extraction") or {}
        draft_quote = (session.get("draft") or {}).get("quote") or {}
        selected_quote = session.get("selected_quote") or {}
        client_obj = clients.get(session.get("client_id") or "")
        client_name = (
            client_obj["name"]
            if client_obj
            else str(extraction.get("client_name") or "")
        )
        budget = (
            selected_quote.get("investment")
            or draft_quote.get("amount")
            or extraction.get("budget")
            or ""
        )
        currency = draft_quote.get("currency") or (client_obj or {}).get("currency") or ""
        time_summary = db.get_session_time_summary(session["id"]) or {}
        hours = time_summary.get("total_hours", 0.0)
        writer.writerow(
            [
                _csv_safe(session["id"]),
                _csv_safe(session.get("title")),
                _csv_safe(client_name),
                _csv_safe(session.get("status")),
                _csv_safe(session.get("locale")),
                _csv_safe(budget),
                _csv_safe(currency),
                _csv_safe(hours),
                _csv_safe(",".join(session.get("tags") or [])),
                "true" if session.get("pinned") else "false",
                _csv_safe(session.get("created_at")),
                _csv_safe(session.get("approved_at") or ""),
            ]
        )
    return buf.getvalue()


def export_clients_csv() -> str:
    """Export all clients as a formula-safe UTF-8 CSV string."""

    db.init_db()
    clients = db.list_clients()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "id",
            "name",
            "company",
            "email",
            "phone",
            "locale",
            "currency",
            "session_count",
            "notes",
            "created_at",
        ]
    )
    for c in clients:
        writer.writerow(
            [
                _csv_safe(c["id"]),
                _csv_safe(c.get("name")),
                _csv_safe(c.get("company")),
                _csv_safe(c.get("email")),
                _csv_safe(c.get("phone")),
                _csv_safe(c.get("locale")),
                _csv_safe(c.get("currency")),
                _csv_safe(c.get("session_count", 0)),
                _csv_safe(c.get("notes")),
                _csv_safe(c.get("created_at")),
            ]
        )
    return buf.getvalue()
