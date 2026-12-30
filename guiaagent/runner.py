"""Agent execution with a real tool loop and optional MCP tools."""

from __future__ import annotations

import json
from typing import Any

from . import db
from .config import Settings
from .llm import LLMError, chat_tool_call
from .mcp import MCPClient, MCPError
from .tools import execute_tool, preview_write_file, tool_api_schemas


class MCPManager:
    def __init__(self, servers: list[dict[str, Any]]):
        self._clients: dict[str, MCPClient] = {}
        self._errors: dict[str, str] = {}
        for server in servers:
            if not server.get("enabled", True):
                continue
            try:
                self._clients[str(server["id"])] = MCPClient(server)
            except MCPError as exc:
                self._errors[str(server["id"])] = str(exc)

    def tool_schemas(self) -> list[dict[str, Any]]:
        schemas: list[dict[str, Any]] = []
        for server_id, client in self._clients.items():
            try:
                tools = client.list_tools()
            except MCPError:
                continue
            for tool in tools:
                name = tool.get("name")
                if not name:
                    continue
                schemas.append(
                    {
                        "type": "function",
                        "function": {
                            "name": f"mcp__{server_id}__{name}",
                            "description": tool.get("description") or f"MCP tool {name} on server {server_id}",
                            "parameters": tool.get("inputSchema")
                            or {"type": "object", "properties": {}},
                        },
                    }
                )
        return schemas

    def call(self, server_id: str, tool_name: str, arguments: dict[str, Any]) -> Any:
        client = self._clients.get(server_id)
        if client is None:
            return {"ok": False, "error": self._errors.get(server_id) or "MCP server is not connected."}
        try:
            return {"ok": True, "result": client.call_tool(tool_name, arguments)}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def close(self) -> None:
        for client in self._clients.values():
            try:
                client.close()
            except Exception:
                pass


def _parse_tool_call(tool_call: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    function = tool_call.get("function") or {}
    name = str(function.get("name") or "")
    raw = function.get("arguments") or "{}"
    if isinstance(raw, str):
        try:
            arguments = json.loads(raw)
        except json.JSONDecodeError:
            arguments = {}
    else:
        arguments = raw if isinstance(raw, dict) else {}
    return name, arguments


def run_agent(
    settings: Settings,
    agent: dict[str, Any],
    message: str,
    *,
    workspace_root: str,
    allow_writes: bool = False,
    max_steps: int = 8,
) -> dict[str, Any]:
    run_id = db.create_agent_run(agent["id"], message)
    mcp_servers = [
        server
        for server in (db.get_mcp_server(server_id) for server in agent.get("mcp_servers") or [])
        if server
    ]
    manager = MCPManager(mcp_servers)
    pending_writes: list[dict[str, Any]] = []
    transcript: list[dict[str, Any]] = [
        {"role": "system", "content": agent.get("system_prompt") or ""},
        {"role": "user", "content": message},
    ]

    tools = tool_api_schemas()
    if agent.get("tools"):
        allowed = set(agent["tools"])
        tools = [tool for tool in tools if tool["function"]["name"] in allowed]
    tools.extend(manager.tool_schemas())

    try:
        for step in range(1, max_steps + 1):
            content, tool_calls = chat_tool_call(settings, transcript, tools)
            transcript.append(
                {
                    "role": "assistant",
                    "content": content,
                    "tool_calls": tool_calls,
                }
            )
            db.add_agent_step(
                run_id,
                step,
                role="assistant",
                content=content,
                tool_name=None,
            )

            if not tool_calls:
                response = content.strip() or "The agent returned no final answer."
                db.finish_agent_run(
                    run_id,
                    response=response,
                    transcript=transcript,
                    status="completed",
                )
                return {
                    "run_id": run_id,
                    "status": "completed",
                    "response": response,
                    "transcript": transcript,
                    "steps": step,
                }

            for tool_call in tool_calls:
                name, arguments = _parse_tool_call(tool_call)
                if name.startswith("mcp__"):
                    parts = name.split("__")
                    if len(parts) != 3:
                        result = {"ok": False, "error": "Invalid MCP tool name."}
                    else:
                        result = manager.call(parts[1], parts[2], arguments)
                elif allow_writes and name == "guia_write_file":
                    preview = preview_write_file(arguments, workspace_root)
                    staged = db.stage_pending_write(
                        run_id,
                        name,
                        arguments,
                        workspace_root,
                        preview["diff"],
                    )
                    pending_writes.append(staged)
                    result = {
                        "ok": True,
                        "pending": True,
                        "write_id": staged["id"],
                        "path": preview["path"],
                        "diff": preview["diff"],
                    }
                elif allow_writes:
                    result = execute_tool(
                        name,
                        arguments,
                        workspace_root=workspace_root,
                        approved=True,
                    )
                else:
                    result = execute_tool(
                        name,
                        arguments,
                        workspace_root=workspace_root,
                        approved=False,
                    )

                tool_message = {
                    "role": "tool",
                    "tool_call_id": tool_call.get("id") or f"call_{step}",
                    "content": json.dumps(result, ensure_ascii=False),
                }
                transcript.append(tool_message)
                db.add_agent_step(
                    run_id,
                    step,
                    role="tool",
                    content=json.dumps(result, ensure_ascii=False),
                    tool_name=name,
                    tool_args=arguments,
                    tool_result=result,
                )

            if pending_writes:
                response = f"{len(pending_writes)} write(s) awaiting approval."
                db.finish_agent_run(
                    run_id,
                    response=response,
                    transcript=transcript,
                    status="awaiting_approval",
                )
                return {
                    "run_id": run_id,
                    "status": "awaiting_approval",
                    "response": response,
                    "transcript": transcript,
                    "steps": step,
                    "pending_writes": pending_writes,
                }

        response = "Maximum steps reached before a final answer."
        db.finish_agent_run(
            run_id,
            response=response,
            transcript=transcript,
            status="max_steps",
        )
        return {
            "run_id": run_id,
            "status": "max_steps",
            "response": response,
            "transcript": transcript,
            "steps": max_steps,
        }
    except Exception as exc:
        db.finish_agent_run(
            run_id,
            response=str(exc),
            transcript=transcript,
            status="error",
        )
        return {
            "run_id": run_id,
            "status": "error",
            "response": str(exc),
            "transcript": transcript,
            "steps": 0,
        }
    finally:
        manager.close()