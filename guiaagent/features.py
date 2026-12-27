"""Capability profiles for lightweight, pick-and-choose installs.

The harness is one application, but not every install needs agents, MCP, or
the full tool loop. Profiles decide which capabilities are available; the API
and UI both use the same list so a hidden feature cannot be called by accident.
"""

from __future__ import annotations

from typing import Iterable

PROFILES: dict[str, dict[str, object]] = {
    "lite": {
        "label": "Lite / Core",
        "summary": "Guided intake, draft, review, export, templates, and memories.",
        "capabilities": ("core",),
    },
    "agents": {
        "label": "Agents",
        "summary": "Core plus custom agents, tool loops, writes, and the write audit.",
        "capabilities": ("core", "agents"),
    },
    "full": {
        "label": "Full",
        "summary": "Agents plus MCP servers and external tool integrations.",
        "capabilities": ("core", "agents", "mcp"),
    },
}

FEATURES: dict[str, dict[str, object]] = {
    "core": {
        "name": "Core workflow",
        "description": "Requests, drafts, revisions, quotes, follow-ups, exports, templates, and memories.",
        "requires": (),
    },
    "agents": {
        "name": "Agents and tool loops",
        "description": "Custom agents, per-file write approvals, run history, and the write audit.",
        "requires": ("core",),
    },
    "mcp": {
        "name": "MCP servers",
        "description": "Local stdio and HTTP MCP tools attached to agents. Connect on use.",
        "requires": ("core", "agents"),
    },
}

VALID_PROFILES = tuple(PROFILES)


def normalize_profile(profile: str | None) -> str:
    value = (profile or "lite").strip().lower()
    if value in {"core", "lite"}:
        return "lite"
    return value if value in PROFILES else "lite"


def capabilities(profile: str | None) -> frozenset[str]:
    profile = normalize_profile(profile)
    return frozenset(PROFILES[profile]["capabilities"])


def missing_capabilities(profile: str | None, required: Iterable[str]) -> list[str]:
    available = capabilities(profile)
    return [cap for cap in required if cap not in available]


def has_capability(profile: str | None, capability: str) -> bool:
    return capability in capabilities(profile)


def feature_list(profile: str | None) -> list[dict[str, object]]:
    available = capabilities(profile)
    result = []
    for cap, definition in FEATURES.items():
        requires = tuple(definition.get("requires", ()))  # type: ignore[arg-type]
        result.append(
            {
                "id": cap,
                "name": definition["name"],
                "description": definition["description"],
                "requires": list(requires),
                "enabled": cap in available,
            }
        )
    return result