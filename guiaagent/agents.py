"""Agent presets, portable JSON, and import validation."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from . import db
from .presets import PRESETS
from .tools import TOOLS

AGENT_EXPORT_SCHEMA = "guiaagent.agent.v1"
AGENTS_BUNDLE_SCHEMA = "guiaagent.agents.v1"


class AgentImportError(ValueError):
    """Raised when an agent payload cannot be imported."""

    def __init__(self, errors: list[str]):
        self.errors = list(errors)
        super().__init__("; ".join(self.errors))


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-") or "agent"


def export_agent_payload(agent: dict[str, Any]) -> dict[str, Any]:
    """Return a JSON-safe agent definition without server-only fields."""

    return {
        "schema": AGENT_EXPORT_SCHEMA,
        "name": agent["name"],
        "slug": agent["slug"],
        "description": agent.get("description", ""),
        "system_prompt": agent.get("system_prompt", ""),
        "model": agent.get("model", ""),
        "tools": list(agent.get("tools") or []),
        "mcp_servers": list(agent.get("mcp_servers") or []),
    }


def export_agents_bundle(
    agents: list[dict[str, Any]],
    *,
    exported_at: str | None = None,
) -> dict[str, Any]:
    return {
        "schema": AGENTS_BUNDLE_SCHEMA,
        "exported_at": exported_at or _now(),
        "agents": [export_agent_payload(agent) for agent in agents],
    }


def validate_agent_payload(
    payload: Any,
    known_mcp_ids: set[str] | None = None,
) -> list[str]:
    """Check an agent object before it hits the database.

    Unknown tool or MCP IDs are rejected: a saved agent pointing at a tool that
    does not exist would fail silently on the first run.
    """

    known_mcp_ids = known_mcp_ids or set()
    if not isinstance(payload, dict):
        return ["Agent must be a JSON object."]

    errors: list[str] = []
    name = payload.get("name")
    if not isinstance(name, str) or not name.strip():
        errors.append("name is required.")

    slug = payload.get("slug")
    if slug is not None and (not isinstance(slug, str) or not slug.strip()):
        errors.append("slug must be a non-empty string when provided.")

    for field in ("description", "system_prompt", "model"):
        if field in payload and not isinstance(payload[field], str):
            errors.append(f"{field} must be a string.")

    tools = payload.get("tools", [])
    if not isinstance(tools, list) or any(not isinstance(tool, str) for tool in tools):
        errors.append("tools must be a list of tool IDs.")
    else:
        if len(set(tools)) != len(tools):
            errors.append("tools contains duplicate IDs.")
        unknown = sorted({tool for tool in tools if tool not in TOOLS})
        if unknown:
            errors.append(f"Unknown tool ID(s): {', '.join(unknown)}.")

    mcp_servers = payload.get("mcp_servers", [])
    if not isinstance(mcp_servers, list) or any(
        not isinstance(server, str) for server in mcp_servers
    ):
        errors.append("mcp_servers must be a list of MCP server IDs.")
    else:
        if len(set(mcp_servers)) != len(mcp_servers):
            errors.append("mcp_servers contains duplicate IDs.")
        unknown = sorted({server for server in mcp_servers if server not in known_mcp_ids})
        if unknown:
            errors.append(f"Unknown MCP server ID(s): {', '.join(unknown)}.")

    return errors


def import_agent_payload(
    payload: dict[str, Any],
    *,
    overwrite: bool = False,
    known_mcp_ids: set[str] | None = None,
) -> dict[str, Any]:
    """Validate and create (or overwrite) one agent.

    Returns a small result dict: ``id``, ``slug``, and ``updated``.
    """

    errors = validate_agent_payload(payload, known_mcp_ids or set())
    if errors:
        raise AgentImportError(errors)

    slug = str(payload.get("slug") or _slugify(str(payload["name"])))
    existing = db.get_agent_by_slug(slug)
    if existing and not overwrite:
        raise AgentImportError([f"Agent slug '{slug}' already exists."])
    if existing and existing["is_preset"]:
        raise AgentImportError([f"Agent slug '{slug}' belongs to a read-only preset."])

    fields = {
        "name": str(payload["name"]).strip(),
        "slug": slug,
        "description": str(payload.get("description", "")),
        "system_prompt": str(payload.get("system_prompt", "")),
        "model": str(payload.get("model", "")),
        "tools": list(payload.get("tools") or []),
        "mcp_servers": list(payload.get("mcp_servers") or []),
    }

    if existing:
        updated = db.update_agent(existing["id"], **fields)
        if updated is None:
            raise AgentImportError([f"Agent '{slug}' could not be updated."])
        return {"id": updated["id"], "slug": updated["slug"], "updated": True}

    created = db.create_agent(**fields)
    return {"id": created["id"], "slug": created["slug"], "updated": False}


def ensure_presets() -> None:
    existing = {agent["slug"] for agent in db.list_agents()}
    for preset in PRESETS:
        if preset["slug"] in existing:
            continue
        db.create_agent(
            name=preset["name"],
            slug=preset["slug"],
            description=preset["description"],
            system_prompt=preset["system_prompt"],
            tools=preset.get("tools", []),
            mcp_servers=preset.get("mcp_servers", []),
            is_preset=True,
        )


def get_agent_or_none(agent_id: str | None) -> dict | None:
    if not agent_id:
        return None
    return db.get_agent(agent_id)


def require_agent(agent_id: str | None) -> dict | None:
    if not agent_id:
        return None
    agent = db.get_agent(agent_id)
    if not agent:
        raise ValueError("Agent not found.")
    return agent