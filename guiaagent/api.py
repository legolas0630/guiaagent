"""FastAPI surface for GuiaAgent."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import db
from .config import get_api_key, load_settings, public_settings, save_settings, set_api_key
from .llm import LLMError, chat
from .workflow import run_workflow

WEB_DIR = Path(__file__).resolve().parent.parent / "web"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="GuiaAgent", version="0.1.0", lifespan=lifespan)


class SettingsIn(BaseModel):
    base_url: str
    model: str
    mock: bool
    locale: str
    api_key: str | None = None


class CreateSessionIn(BaseModel):
    input_text: str
    locale: str = "es"


class DraftIn(BaseModel):
    draft: dict[str, Any]


class ApproveIn(BaseModel):
    draft: dict[str, Any] | None = None


def _locale(locale: str | None) -> str:
    return "es" if (locale or "es").lower().startswith("es") else "en"


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "guiaagent"}


@app.get("/api/settings")
def get_settings() -> dict[str, Any]:
    return public_settings(load_settings())


@app.put("/api/settings")
def put_settings(payload: SettingsIn) -> dict[str, Any]:
    settings = load_settings()
    settings.base_url = payload.base_url.strip() or settings.base_url
    settings.model = payload.model.strip() or settings.model
    settings.mock = payload.mock
    settings.locale = _locale(payload.locale)

    if payload.api_key:
        set_api_key(payload.api_key)
    elif not settings.mock and not get_api_key():
        raise HTTPException(status_code=400, detail="Enter an API key or enable demo mode.")

    save_settings(settings)
    return public_settings(settings)


@app.post("/api/settings/test")
def test_settings() -> JSONResponse:
    settings = load_settings()
    if settings.mock:
        return JSONResponse({"ok": True, "message": "Demo mode active."})
    try:
        reply = chat(settings, "You are a connectivity check.", "Reply with OK.")
        return JSONResponse({"ok": True, "message": reply[:200]})
    except Exception as exc:
        return JSONResponse(status_code=502, content={"ok": False, "message": str(exc)})


@app.get("/api/sessions")
def list_sessions() -> list[dict[str, Any]]:
    return db.list_sessions()


@app.post("/api/sessions")
def create_session(payload: CreateSessionIn) -> dict[str, Any]:
    text = payload.input_text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="The request cannot be empty.")
    locale = _locale(payload.locale)
    session = db.create_session(text, locale)
    try:
        result = run_workflow(load_settings(), session["id"], text, locale)
    except Exception as exc:
        db.set_status(session["id"], "error")
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return result or session


@app.get("/api/sessions/{session_id}")
def get_session(session_id: str) -> dict[str, Any]:
    session = db.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    return session


@app.post("/api/sessions/{session_id}/draft")
def save_draft(session_id: str, payload: DraftIn) -> dict[str, Any]:
    if not db.get_session(session_id):
        raise HTTPException(status_code=404, detail="Session not found.")
    db.save_draft(session_id, payload.draft)
    return db.get_session(session_id)  # type: ignore[return-value]


@app.post("/api/sessions/{session_id}/approve")
def approve(session_id: str, payload: ApproveIn) -> dict[str, Any]:
    if not db.get_session(session_id):
        raise HTTPException(status_code=404, detail="Session not found.")
    if payload.draft:
        db.save_draft(session_id, payload.draft)
    return db.approve_draft(session_id)  # type: ignore[return-value]


@app.post("/api/sessions/{session_id}/export")
def export_session(session_id: str) -> dict[str, str]:
    session = db.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    if not session.get("draft"):
        raise HTTPException(status_code=409, detail="No draft to export yet.")

    extraction = session.get("extraction") or {}
    draft = session["draft"]
    lines = [
        f"# {draft.get('subject') or session.get('title') or 'GuiaAgent'}",
        "",
        f"Cliente: {extraction.get('client_name', '—')}",
        f"Proyecto: {extraction.get('project', '—')}",
        f"Presupuesto: {extraction.get('budget', '—')}",
        f"Plazo: {extraction.get('deadline', '—')}",
        "",
        draft.get("body", ""),
        "",
        "## Next steps",
        "",
    ]
    lines.extend(f"- {step}" for step in draft.get("next_steps", []))
    lines.append("")
    lines.append(f"_Exported by GuiaAgent on {session.get('updated_at')}_")
    return {
        "filename": f"guiaagent-{session_id[:8]}.md",
        "content": "\n".join(lines),
    }


app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")