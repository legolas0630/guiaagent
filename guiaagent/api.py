"""FastAPI surface for GuiaAgent."""

from __future__ import annotations

import difflib
import re
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import Body, FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import db
from .features import capabilities, feature_list, normalize_profile
from .agents import (
    AgentImportError,
    ensure_presets,
    export_agent_payload,
    export_agents_bundle,
    import_agent_payload,
    require_agent,
)
from .config import (
    get_api_key,
    is_local_base_url,
    load_settings,
    public_settings,
    save_settings,
    set_api_key,
)
from .llm import LLMError, chat
from .mcp import MCPError, connect_and_list_tools
from .runner import run_agent as run_agent_loop
from .templates import (
    TemplateError,
    create_template,
    delete_template,
    get_template,
    list_templates,
    update_template,
)
from .workflow import MAX_CONTEXT_FILES, build_followup, build_quote_options, run_workflow

def _web_dir() -> Path:
    """Locate the static web assets.

    Source runs keep them next to the package (``<repo>/web``); an installed
    wheel ships them inside the package (``guiaagent/web``).
    """

    packaged = Path(__file__).resolve().parent / "web"
    if (packaged / "index.html").is_file():
        return packaged
    source = Path(__file__).resolve().parent.parent / "web"
    if (source / "index.html").is_file():
        return source
    raise RuntimeError(
        "Web assets not found. Run from a source checkout or install the "
        "packaged wheel (`pip install guiaagent`), which bundles the UI."
    )


WEB_DIR = _web_dir()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.init_db()
    ensure_presets()
    yield


app = FastAPI(title="GuiaAgent", version="0.1.0", lifespan=lifespan)


class SettingsIn(BaseModel):
    base_url: str
    model: str
    mock: bool
    locale: str
    mode: str = "full"
    api_key: str | None = None


class CreateSessionIn(BaseModel):
    input_text: str
    locale: str = "es"
    agent_id: str | None = None
    template_id: str | None = None
    workspace_root: str = "."
    context_files: list[str] = []


class AgentIn(BaseModel):
    name: str
    slug: str | None = None
    description: str = ""
    system_prompt: str = ""
    model: str = ""
    tools: list[str] = []
    mcp_servers: list[str] = []


class AgentRunIn(BaseModel):
    message: str
    workspace_root: str = "."
    allow_writes: bool = False


class RejectWriteIn(BaseModel):
    reason: str | None = None


class MCPIn(BaseModel):
    name: str
    command: str | None = None
    args: list[str] = []
    env: dict[str, str] = {}
    url: str | None = None
    enabled: bool = True


class DraftIn(BaseModel):
    draft: dict[str, Any]


class ApproveIn(BaseModel):
    draft: dict[str, Any] | None = None
    note: str = ""


class ChangesRequestIn(BaseModel):
    note: str = ""


class SelectQuoteIn(BaseModel):
    index: int


class ApplyQuoteIn(BaseModel):
    index: int


class SessionBackupIn(BaseModel):
    payload: dict[str, Any]
    replace: bool = False


class BundleBackupIn(BaseModel):
    payload: dict[str, Any]
    replace: bool = False


class MemoryIn(BaseModel):
    key: str
    value: str


class MemoryValueIn(BaseModel):
    value: str


class FollowupIn(BaseModel):
    note: str = ""
    template_id: str | None = None


class FollowupSaveIn(BaseModel):
    draft: dict[str, Any]


class QuoteOptionsIn(BaseModel):
    note: str = ""
    template_id: str | None = None


class TemplateIn(BaseModel):
    id: str | None = None
    name: str
    description: str = ""
    # Kept as raw values so the domain layer returns one consistent 400 for
    # malformed prompts instead of Pydantic's 422.
    prompt: dict[str, Any] = {}


def _locale(locale: str | None) -> str:
    return "es" if (locale or "es").lower().startswith("es") else "en"


def _slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-") or "agent"


def _ensure_capability(capability: str, action: str) -> None:
    profile = load_settings().mode
    if capability not in capabilities(profile):
        raise HTTPException(
            status_code=403,
            detail=f"{action} requires the {capability} capability ({profile} profile).",
        )


def _ensure_agents(action: str) -> None:
    _ensure_capability("agents", action)


def _ensure_mcp(action: str) -> None:
    _ensure_capability("mcp", action)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "guiaagent"}


@app.get("/api/bootstrap")
def bootstrap() -> dict[str, Any]:
    settings = load_settings()
    return {
        "profile": settings.mode,
        "capabilities": sorted(capabilities(settings.mode)),
        "features": feature_list(settings.mode),
        "settings": public_settings(settings),
    }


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
    settings.mode = normalize_profile(payload.mode)

    if payload.api_key:
        set_api_key(payload.api_key)
    elif (
        not settings.mock
        and not get_api_key()
        and not is_local_base_url(settings.base_url)
    ):
        raise HTTPException(
            status_code=400,
            detail="Enter an API key, use a localhost/127.0.0.1 endpoint without a key, or enable demo mode.",
        )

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


@app.get("/api/templates")
def get_templates() -> list[dict[str, Any]]:
    """Built-ins first, then saved templates; ``source`` tells them apart."""

    return list_templates()


@app.post("/api/templates", status_code=201)
def post_template(payload: TemplateIn) -> dict[str, Any]:
    try:
        return create_template(payload.model_dump())
    except TemplateError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@app.put("/api/templates/{template_id}")
def put_template(template_id: str, payload: TemplateIn) -> dict[str, Any]:
    # The id in the path is authoritative: renaming an id is not supported,
    # so a body id cannot orphan existing sessions that reference it.
    try:
        return update_template(template_id, payload.model_dump())
    except TemplateError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@app.delete("/api/templates/{template_id}")
def remove_template(template_id: str) -> dict[str, bool]:
    try:
        delete_template(template_id)
    except TemplateError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return {"deleted": True}


@app.get("/api/memories")
def get_memories() -> list[dict[str, str]]:
    return db.list_memories()


@app.put("/api/memories")
def put_memory(payload: MemoryIn) -> list[dict[str, str]]:
    key = payload.key.strip()
    if not key:
        raise HTTPException(status_code=400, detail="Memory key cannot be empty.")
    db.add_memory(key, payload.value)
    return db.list_memories()


@app.delete("/api/memories/{key}")
def delete_memory(key: str) -> dict[str, bool]:
    if not db.delete_memory(key):
        raise HTTPException(status_code=404, detail="Memory not found.")
    return {"deleted": True}


@app.put("/api/memories/{key}")
def update_memory(key: str, payload: MemoryValueIn) -> list[dict[str, str]]:
    if not db.update_memory(key, payload.value):
        raise HTTPException(status_code=404, detail="Memory not found.")
    return db.list_memories()


@app.get("/api/memories/{key}/history")
def memory_history(key: str) -> dict[str, Any]:
    return {"key": key, "versions": db.list_memory_versions(key)}


def _clean_context_files(values: list[str]) -> list[str]:
    files: list[str] = []
    for raw in values:
        value = str(raw).strip()
        if not value:
            continue
        if value not in files:
            files.append(value)
    if len(files) > MAX_CONTEXT_FILES:
        raise HTTPException(400, f"At most {MAX_CONTEXT_FILES} context files per run.")
    return files


@app.post("/api/sessions")
def create_session(payload: CreateSessionIn) -> dict[str, Any]:
    text = payload.input_text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="The request cannot be empty.")
    locale = _locale(payload.locale)
    workspace_root = payload.workspace_root.strip() or "."
    if "\x00" in workspace_root:
        raise HTTPException(status_code=400, detail="Invalid workspace path.")
    context_files = _clean_context_files(payload.context_files)
    try:
        agent = require_agent(payload.agent_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    template = get_template(payload.template_id) if payload.template_id else None
    if payload.template_id and not template:
        raise HTTPException(status_code=400, detail="Template not found.")
    session = db.create_session(text, locale, payload.agent_id)
    try:
        result = run_workflow(
            load_settings(),
            session["id"],
            text,
            locale,
            agent=agent,
            template=template,
            workspace_root=workspace_root,
            context_files=context_files,
        )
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


class RenameSessionIn(BaseModel):
    title: str


@app.patch("/api/sessions/{session_id}")
def rename_session(session_id: str, payload: RenameSessionIn) -> dict[str, Any]:
    if not db.get_session(session_id):
        raise HTTPException(status_code=404, detail="Session not found.")
    try:
        session = db.rename_session(session_id, payload.title)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    return session


@app.post("/api/sessions/{session_id}/duplicate")
def duplicate_session(session_id: str) -> dict[str, Any]:
    session = db.duplicate_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    return {
        "session": session,
        "revision_count": len(db.list_draft_revisions(session["id"])),
    }


@app.post("/api/sessions/{session_id}/draft")
def save_draft(session_id: str, payload: DraftIn) -> dict[str, Any]:
    if not db.get_session(session_id):
        raise HTTPException(status_code=404, detail="Session not found.")
    db.save_draft(session_id, payload.draft)
    return db.get_session(session_id)  # type: ignore[return-value]


@app.get("/api/sessions/{session_id}/revisions")
def list_draft_revisions(session_id: str) -> list[dict[str, Any]]:
    if not db.get_session(session_id):
        raise HTTPException(status_code=404, detail="Session not found.")
    return db.list_draft_revisions(session_id)


@app.get("/api/sessions/{session_id}/revisions/{revision_id}/diff")
def revision_diff(session_id: str, revision_id: str) -> dict[str, Any]:
    if not db.get_session(session_id):
        raise HTTPException(status_code=404, detail="Session not found.")
    revisions = db.list_draft_revisions(session_id)
    revision = next((item for item in revisions if item["id"] == revision_id), None)
    if not revision:
        raise HTTPException(status_code=404, detail="Draft revision not found.")
    session = db.get_session(session_id)
    before = revision.get("draft") or {}
    after = session.get("draft") or {}
    diff = "\n".join(
        difflib.unified_diff(
            (before.get("body") or "").splitlines(),
            (after.get("body") or "").splitlines(),
            fromfile="revision",
            tofile="current",
            lineterm="",
        )
    )
    return {
        "revision_id": revision_id,
        "before": before,
        "after": after,
        "diff": diff,
    }


@app.post("/api/sessions/{session_id}/revisions/{revision_id}/restore")
def restore_draft_revision(
    session_id: str, revision_id: str
) -> dict[str, Any]:
    if not db.get_session(session_id):
        raise HTTPException(status_code=404, detail="Session not found.")
    updated = db.restore_draft_revision(session_id, revision_id)
    if not updated:
        raise HTTPException(status_code=404, detail="Draft revision not found.")
    return updated


@app.post("/api/sessions/{session_id}/approve")
def approve(session_id: str, payload: ApproveIn) -> dict[str, Any]:
    if not db.get_session(session_id):
        raise HTTPException(status_code=404, detail="Session not found.")
    if payload.draft:
        db.save_draft(session_id, payload.draft)
    return db.approve_draft(session_id, payload.note)  # type: ignore[return-value]


@app.post("/api/sessions/{session_id}/changes")
def request_changes(session_id: str, payload: ChangesRequestIn) -> dict[str, Any]:
    if not db.get_session(session_id):
        raise HTTPException(status_code=404, detail="Session not found.")
    return db.request_changes(session_id, payload.note)  # type: ignore[return-value]


@app.post("/api/sessions/{session_id}/quote-options/select")
def select_quote_option(session_id: str, payload: SelectQuoteIn) -> dict[str, Any]:
    if not db.get_session(session_id):
        raise HTTPException(status_code=404, detail="Session not found.")
    updated = db.select_quote_option(session_id, payload.index)
    if not updated:
        raise HTTPException(status_code=400, detail="Invalid quote option index.")
    return updated


@app.get("/api/export")
def export_all_sessions() -> dict[str, Any]:
    sessions = db.list_sessions(limit=200)
    items = []
    for summary in sessions:
        session = db.get_session(summary["id"])
        if not session:
            continue
        items.append(
            {
                "session": session,
                "draft_revisions": db.list_draft_revisions(session["id"]),
            }
        )
    return {
        "schema_version": 1,
        "exported_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sessions": items,
        "templates": db.list_workflow_templates(),
        "memories": db.list_memories(),
    }


@app.post("/api/sessions/import-bundle")
def import_bundle(payload: BundleBackupIn) -> dict[str, Any]:
    items = payload.payload.get("sessions")
    templates = payload.payload.get("templates", [])
    memories = payload.payload.get("memories", [])
    if not isinstance(items, list):
        raise HTTPException(status_code=400, detail="Backup has no sessions.")
    if not isinstance(templates, list) or not isinstance(memories, list):
        raise HTTPException(
            status_code=400, detail="Backup templates and memories must be lists."
        )
    if not items and not templates and not memories:
        raise HTTPException(status_code=400, detail="Backup has no sessions.")
    imported_ids = []
    replaced = 0
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get("session"), dict):
            raise HTTPException(status_code=400, detail="Invalid backup session.")
        original_id = item["session"].get("id")
        existed = bool(
            payload.replace and original_id and db.get_session(original_id)
        )
        try:
            session = db.import_session_backup(item, replace=payload.replace)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if existed:
            replaced += 1
        imported_ids.append(session["id"])

    templates_imported = 0
    templates_skipped = 0
    for template in templates:
        if not isinstance(template, dict) or not template.get("id"):
            raise HTTPException(status_code=400, detail="Invalid backup template.")
        if not isinstance(template.get("prompt"), dict):
            raise HTTPException(
                status_code=400, detail="Invalid backup template prompt."
            )
        template_id = str(template["id"])
        existing = db.get_workflow_template(template_id)
        if existing and not payload.replace:
            templates_skipped += 1
            continue
        if existing:
            db.update_workflow_template(
                template_id,
                name=str(template.get("name") or template_id),
                description=str(template.get("description") or ""),
                prompt=template["prompt"],
            )
        else:
            db.create_workflow_template(
                template_id,
                name=str(template.get("name") or template_id),
                description=str(template.get("description") or ""),
                prompt=template["prompt"],
            )
        templates_imported += 1

    memories_imported = 0
    existing_memories = {item["key"]: item for item in db.list_memories()}
    for memory in memories:
        if (
            not isinstance(memory, dict)
            or not isinstance(memory.get("key"), str)
            or not memory["key"]
            or not isinstance(memory.get("value"), str)
        ):
            raise HTTPException(status_code=400, detail="Invalid backup memory.")
        key = memory["key"]
        if key in existing_memories and not payload.replace:
            continue
        db.add_memory(key, memory["value"])
        memories_imported += 1

    return {
        "imported": len(imported_ids),
        "session_ids": imported_ids,
        "replaced": replaced,
        "templates_imported": templates_imported,
        "templates_skipped": templates_skipped,
        "memories_imported": memories_imported,
    }


@app.post("/api/sessions/import")
def import_session(payload: SessionBackupIn) -> dict[str, Any]:
    original_id = (payload.payload.get("session") or {}).get("id")
    existed = bool(payload.replace and original_id and db.get_session(original_id))
    try:
        session = db.import_session_backup(payload.payload, replace=payload.replace)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "session": session,
        "revision_count": len(db.list_draft_revisions(session["id"])),
        "replaced": existed,
    }


@app.post("/api/sessions/{session_id}/quote-options/apply")
def apply_quote_option(session_id: str, payload: ApplyQuoteIn) -> dict[str, Any]:
    if not db.get_session(session_id):
        raise HTTPException(status_code=404, detail="Session not found.")
    session = db.get_session(session_id)
    if not session.get("draft"):
        raise HTTPException(status_code=409, detail="Session has no draft yet.")
    updated = db.apply_quote_option(session_id, payload.index)
    if not updated:
        raise HTTPException(status_code=400, detail="Invalid quote option index.")
    return updated


@app.get("/api/sessions/{session_id}/export.json")
def export_session_json(session_id: str) -> JSONResponse:
    session = db.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    payload = {
        "schema_version": 1,
        "exported_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "session": session,
        "draft_revisions": db.list_draft_revisions(session_id),
    }
    return JSONResponse(
        payload,
        headers={
            "Content-Disposition": (
                f'attachment; filename="guiaagent-{session_id[:8]}.json"'
            )
        },
    )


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
    if session.get("status") == "approved":
        lines.extend(
            [
                "## Aprobación",
                "",
                f"Fecha: {session.get('approved_at') or '—'}",
            ]
        )
        if session.get("approval_note"):
            lines.extend(["", f"Nota: {session.get('approval_note')}"])
        lines.append("")
    if session.get("status") == "changes_requested":
        lines.extend(
            [
                "## Cambios solicitados",
                "",
                f"Fecha: {session.get('changes_requested_at') or '—'}",
            ]
        )
        if session.get("changes_note"):
            lines.extend(["", f"Nota: {session.get('changes_note')}"])
        lines.append("")
    if session.get("selected_quote"):
        selected = session["selected_quote"]
        lines.extend(
            [
                "## Opcion seleccionada",
                "",
                f"Opción: {selected.get('name', '—')}",
                f"Inversión: {selected.get('investment', '—')}",
                f"Plazo: {selected.get('timeline', '—')}",
                "",
                f"Alcance: {selected.get('scope', '—')}",
            ]
        )
        steps = selected.get("next_steps") or []
        if steps:
            lines.extend(["", "Siguientes pasos:", ""])
            lines.extend(f"- {step}" for step in steps)
        lines.append("")
    lines.append(f"_Exported by GuiaAgent on {session.get('updated_at')}_")
    return {
        "filename": f"guiaagent-{session_id[:8]}.md",
        "content": "\n".join(lines),
    }


@app.post("/api/sessions/{session_id}/followup")
def create_followup(session_id: str, payload: FollowupIn) -> dict[str, Any]:
    session = db.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    extraction = session.get("extraction")
    draft = session.get("draft")
    if not extraction or not draft:
        raise HTTPException(status_code=409, detail="Session has no extraction/draft yet.")
    template = get_template(payload.template_id) if payload.template_id else None
    if payload.template_id and not template:
        raise HTTPException(status_code=400, detail="Template not found.")
    followup = build_followup(
        load_settings(),
        extraction,
        draft,
        session.get("locale", "es"),
        note=payload.note,
        template=template,
        memories=db.list_memories(),
    )
    db.save_followup(session_id, followup)
    return db.get_session(session_id)


@app.put("/api/sessions/{session_id}/followup")
def save_followup(session_id: str, payload: FollowupSaveIn) -> dict[str, Any]:
    if not db.get_session(session_id):
        raise HTTPException(status_code=404, detail="Session not found.")
    db.save_followup(session_id, payload.draft)
    return db.get_session(session_id)


@app.post("/api/sessions/{session_id}/quote-options")
def create_quote_options(session_id: str, payload: QuoteOptionsIn) -> dict[str, Any]:
    session = db.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    extraction = session.get("extraction")
    draft = session.get("draft")
    if not extraction or not draft:
        raise HTTPException(status_code=409, detail="Session has no extraction/draft yet.")
    template = get_template(payload.template_id) if payload.template_id else None
    if payload.template_id and not template:
        raise HTTPException(status_code=400, detail="Template not found.")
    options = build_quote_options(
        load_settings(),
        extraction,
        draft,
        session.get("locale", "es"),
        note=payload.note,
        template=template,
        memories=db.list_memories(),
    )
    db.save_quote_options(session_id, options)
    return db.get_session(session_id)


@app.get("/api/agents")
def list_agents() -> list[dict[str, Any]]:
    _ensure_agents("Agent management")
    ensure_presets()
    return db.list_agents()


@app.post("/api/agents")
def create_agent(payload: AgentIn) -> dict[str, Any]:
    _ensure_agents("Agent management")
    slug = payload.slug or _slugify(payload.name)
    try:
        return db.create_agent(
            name=payload.name,
            slug=slug,
            description=payload.description,
            system_prompt=payload.system_prompt,
            model=payload.model,
            tools=payload.tools,
            mcp_servers=payload.mcp_servers,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


class AgentImportIn(BaseModel):
    payload: dict[str, Any]
    overwrite: bool = False


@app.get("/api/agents/export")
def export_agents() -> dict[str, Any]:
    """Export custom agents as a portable JSON bundle (presets ship with the app)."""

    _ensure_agents("Agent export")
    ensure_presets()
    custom = [agent for agent in db.list_agents() if not agent["is_preset"]]
    return export_agents_bundle(custom)


@app.get("/api/agents/{agent_id}/export")
def export_agent(agent_id: str) -> dict[str, Any]:
    _ensure_agents("Agent export")
    agent = db.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found.")
    return export_agent_payload(agent)


@app.post("/api/agents/import")
def import_agents(payload: AgentImportIn) -> dict[str, Any]:
    """Import one agent or a bundle, validating every tool and MCP ID first."""

    _ensure_agents("Agent import")
    body = payload.payload
    overwrite = payload.overwrite or bool(body.get("overwrite"))

    if isinstance(body.get("agents"), list):
        entries = body["agents"]
    elif "name" in body:
        entries = [body]
    else:
        raise HTTPException(
            status_code=400,
            detail="Import body must be an agent object or a bundle with an 'agents' list.",
        )

    known_mcp = {server["id"] for server in db.list_mcp_servers()}
    imported: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    errors: list[dict[str, Any]] = []

    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            errors.append({"index": index, "errors": ["Agent must be a JSON object."]})
            continue
        try:
            result = import_agent_payload(
                entry,
                overwrite=overwrite,
                known_mcp_ids=known_mcp,
            )
        except AgentImportError as exc:
            errors.append({"index": index, "slug": entry.get("slug"), "errors": exc.errors})
            continue
        target = skipped if result["updated"] else imported
        target.append({"id": result["id"], "slug": result["slug"]})

    if not imported and not skipped:
        detail = "; ".join(
            f"item {item['index']}: {'; '.join(item['errors'])}" for item in errors[:3]
        )
        raise HTTPException(status_code=400, detail=detail or "No agents to import.")

    return {
        "imported": imported,
        "skipped": skipped,
        "errors": errors,
        "count": len(imported) + len(skipped),
    }


@app.patch("/api/agents/{agent_id}")
def update_agent(agent_id: str, payload: AgentIn) -> dict[str, Any]:
    _ensure_agents("Agent management")
    agent = db.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found.")
    if agent["is_preset"]:
        raise HTTPException(status_code=400, detail="Presets are read-only. Create a custom agent instead.")
    updated = db.update_agent(
        agent_id,
        name=payload.name,
        slug=payload.slug or _slugify(payload.name),
        description=payload.description,
        system_prompt=payload.system_prompt,
        model=payload.model,
        tools=payload.tools,
        mcp_servers=payload.mcp_servers,
    )
    return updated or agent


@app.delete("/api/agents/{agent_id}")
def delete_agent(agent_id: str) -> dict[str, bool]:
    _ensure_agents("Agent management")
    if not db.delete_agent(agent_id):
        raise HTTPException(status_code=400, detail="Presets cannot be deleted or agent not found.")
    return {"deleted": True}


@app.post("/api/agents/{agent_id}/run")
def run_agent(agent_id: str, payload: AgentRunIn) -> dict[str, Any]:
    _ensure_agents("Agent runs")
    agent = db.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found.")
    settings = load_settings()
    if agent.get("model"):
        settings.model = agent["model"]
    return run_agent_loop(
        settings,
        agent,
        payload.message,
        workspace_root=payload.workspace_root,
        allow_writes=payload.allow_writes,
    )


@app.get("/api/agent-runs/{run_id}")
def agent_run_detail(run_id: str) -> dict[str, Any]:
    _ensure_agents("Agent runs")
    run = db.get_agent_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Agent run not found.")
    return run


@app.get("/api/write-decisions")
def write_decisions(limit: int = Query(100, ge=1, le=500)) -> dict[str, Any]:
    _ensure_agents("Agent runs")
    return {"writes": db.list_write_decisions(limit)}


@app.get("/api/write-decisions/export")
def export_write_decisions(limit: int = Query(500, ge=1, le=500)) -> dict[str, Any]:
    _ensure_agents("Agent runs")
    writes = db.list_write_decisions(limit)
    return {
        "schema": "guiaagent.write-decisions/1",
        "generated_at": db._now(),
        "count": len(writes),
        "writes": writes,
    }


def _finalize_pending_run(run_id: str) -> dict[str, Any]:
    run = db.get_agent_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Agent run not found.")
    pending = [item for item in run.get("pending_writes", []) if item["status"] == "pending"]
    if not pending:
        approved = any(item["status"] == "approved" for item in run["pending_writes"])
        response = "Writes approved." if approved else "Writes rejected."
        db.finish_agent_run(
            run_id,
            response=response,
            transcript=run["transcript"],
            status="completed",
        )
        run = db.get_agent_run(run_id)
    return run


@app.post("/api/agent-runs/{run_id}/writes/{write_id}/approve")
def approve_pending_write(run_id: str, write_id: str) -> dict[str, Any]:
    _ensure_agents("Agent runs")
    pending = db.resolve_pending_write(run_id, write_id, "approve")
    if not pending:
        raise HTTPException(status_code=404, detail="Pending write not found.")
    return _finalize_pending_run(run_id)


@app.post("/api/agent-runs/{run_id}/writes/{write_id}/reject")
def reject_pending_write(
    run_id: str, write_id: str, payload: RejectWriteIn | None = None
) -> dict[str, Any]:
    _ensure_agents("Agent runs")
    reason = payload.reason if payload else None
    pending = db.resolve_pending_write(run_id, write_id, "reject", reason=reason)
    if not pending:
        raise HTTPException(status_code=404, detail="Pending write not found.")
    return _finalize_pending_run(run_id)


@app.get("/api/agents/{agent_id}/runs")
def agent_runs(agent_id: str) -> list[dict[str, Any]]:
    _ensure_agents("Agent runs")
    if not db.get_agent(agent_id):
        raise HTTPException(status_code=404, detail="Agent not found.")
    return db.list_agent_runs(agent_id)


@app.get("/api/mcp/servers")
def list_mcp_servers() -> list[dict[str, Any]]:
    _ensure_mcp("MCP management")
    return db.list_mcp_servers()


@app.post("/api/mcp/servers")
def create_mcp_server(payload: MCPIn) -> dict[str, Any]:
    _ensure_mcp("MCP management")
    if not payload.command and not payload.url:
        raise HTTPException(status_code=400, detail="Provide a command or a URL.")
    return db.create_mcp_server(
        name=payload.name,
        command=payload.command,
        args=payload.args,
        env=payload.env,
        url=payload.url,
        enabled=payload.enabled,
    )


@app.patch("/api/mcp/servers/{server_id}")
def update_mcp_server(server_id: str, payload: MCPIn) -> dict[str, Any]:
    _ensure_mcp("MCP management")
    if not db.get_mcp_server(server_id):
        raise HTTPException(status_code=404, detail="MCP server not found.")
    if not payload.command and not payload.url:
        raise HTTPException(status_code=400, detail="Provide a command or a URL.")
    return db.update_mcp_server(
        server_id,
        name=payload.name,
        command=payload.command,
        args=payload.args,
        env=payload.env,
        url=payload.url,
        enabled=payload.enabled,
    )


@app.delete("/api/mcp/servers/{server_id}")
def delete_mcp_server(server_id: str) -> dict[str, bool]:
    _ensure_mcp("MCP management")
    if not db.delete_mcp_server(server_id):
        raise HTTPException(status_code=404, detail="MCP server not found.")
    return {"deleted": True}


@app.post("/api/mcp/servers/{server_id}/test")
def test_mcp_server(server_id: str) -> dict[str, Any]:
    _ensure_mcp("MCP management")
    server = db.get_mcp_server(server_id)
    if not server:
        raise HTTPException(status_code=404, detail="MCP server not found.")
    try:
        tools = connect_and_list_tools(server)
        return {"ok": True, "tools": tools}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")