"""Tool registry and execution boundary.

The model may propose a tool; this module decides whether it can run. Read-only
tools are safe by default. Writes are side effects and require an explicit
approval token from the host application, which is intentionally not implemented
in the UI yet.
"""

from __future__ import annotations

import difflib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

READ_LIMIT = 200_000
LIST_LIMIT = 200


class ToolError(Exception):
    pass


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    side_effect: str
    parameters: dict[str, Any]


def _resolve(root: Path, raw_path: str) -> Path:
    root = root.resolve()
    path = Path(raw_path).expanduser()
    candidate = path if path.is_absolute() else root / path
    try:
        candidate.resolve().relative_to(root)
    except ValueError as exc:
        raise ToolError("Path is outside the workspace.") from exc
    return candidate


def read_file(args: dict[str, Any], root: Path) -> dict[str, Any]:
    path = _resolve(root, str(args.get("path", "")))
    if not path.exists():
        raise ToolError("File does not exist.")
    if not path.is_file():
        raise ToolError("Path is not a file.")
    text = path.read_text(encoding="utf-8", errors="replace")
    if len(text) > READ_LIMIT:
        text = text[:READ_LIMIT] + "\n\n[truncated]"
    return {"path": str(path), "content": text, "bytes": path.stat().st_size}


def list_files(args: dict[str, Any], root: Path) -> dict[str, Any]:
    path = _resolve(root, str(args.get("path", ".")))
    if not path.exists():
        raise ToolError("Directory does not exist.")
    if not path.is_dir():
        raise ToolError("Path is not a directory.")
    entries = []
    for child in sorted(path.iterdir())[:LIST_LIMIT]:
        entries.append(
            {
                "name": child.name,
                "type": "directory" if child.is_dir() else "file",
                "bytes": child.stat().st_size if child.is_file() else None,
            }
        )
    return {"path": str(path), "entries": entries}


def preview_write_file(args: dict[str, Any], root: Path) -> dict[str, Any]:
    root = Path(root)
    path = _resolve(root, str(args.get("path", "")))
    content = str(args.get("content", ""))
    existed = path.exists()
    before = path.read_text(encoding="utf-8", errors="replace") if existed else ""
    diff = "\n".join(
        difflib.unified_diff(
            before.splitlines(),
            content.splitlines(),
            fromfile="before",
            tofile="after",
            lineterm="",
        )
    )
    if len(diff) > 20_000:
        diff = diff[:20_000] + "\n[truncated]"
    return {
        "path": str(path),
        "bytes": len(content.encode("utf-8")),
        "created": not existed,
        "diff": diff,
    }


def write_file(args: dict[str, Any], root: Path) -> dict[str, Any]:
    path = _resolve(root, str(args.get("path", "")))
    content = str(args.get("content", ""))
    existed = path.exists()
    before = path.read_text(encoding="utf-8", errors="replace") if existed else ""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    diff = "\n".join(
        difflib.unified_diff(
            before.splitlines(),
            content.splitlines(),
            fromfile="before",
            tofile="after",
            lineterm="",
        )
    )
    if len(diff) > 20_000:
        diff = diff[:20_000] + "\n[truncated]"
    return {
        "path": str(path),
        "bytes": len(content.encode("utf-8")),
        "created": not existed,
        "diff": diff,
    }


TOOLS: dict[str, Tool] = {
    "guia_read_file": Tool(
        "guia_read_file",
        "Read a text file inside the workspace.",
        "read",
        {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Workspace-relative path."}},
            "required": ["path"],
        },
    ),
    "guia_list_files": Tool(
        "guia_list_files",
        "List files and folders inside the workspace.",
        "read",
        {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Workspace-relative directory.", "default": "."}},
            "required": [],
        },
    ),
    "guia_write_file": Tool(
        "guia_write_file",
        "Create or overwrite a text file inside the workspace. Requires approval.",
        "write",
        {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "content": {"type": "string"},
            },
            "required": ["path", "content"],
        },
    ),
}


def execute_tool(
    name: str,
    args: dict[str, Any],
    *,
    workspace_root: str | Path,
    approved: bool = False,
) -> dict[str, Any]:
    tool = TOOLS.get(name)
    if tool is None:
        return {"ok": False, "error": f"Unknown tool: {name}"}
    if tool.side_effect != "read" and not approved:
        return {"ok": False, "error": "Approval required for side-effecting tools."}
    try:
        if name == "guia_read_file":
            result = read_file(args, Path(workspace_root))
        elif name == "guia_list_files":
            result = list_files(args, Path(workspace_root))
        elif name == "guia_write_file":
            result = write_file(args, Path(workspace_root))
        else:
            raise ToolError("Tool is not implemented.")
        return {"ok": True, "result": result}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def tool_schemas() -> list[dict[str, Any]]:
    return [
        {
            "name": tool.name,
            "description": tool.description,
            "parameters": tool.parameters,
        }
        for tool in TOOLS.values()
    ]


def tool_api_schemas() -> list[dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.parameters,
            },
        }
        for tool in TOOLS.values()
    ]


def log_tool_call(
    session_id: str | None,
    name: str,
    args: dict[str, Any],
    result: dict[str, Any],
) -> None:
    from . import db

    db.log_tool_call(
        session_id,
        name,
        args,
        result,
        None if result.get("ok") else result.get("error"),
    )