"""Agent presets and small helpers."""

from __future__ import annotations

from . import db
from .presets import PRESETS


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