"""Minimal MCP client for GuiaAgent.

Supports MCP stdio servers (local commands) and HTTP streamable/SSE endpoints.
The client is intentionally small: initialize, list tools, call one tool, close.
"""

from __future__ import annotations

import json
import os
import queue
import subprocess
import threading
import time
from typing import Any

import httpx


class MCPError(Exception):
    pass


def _text_from_content(content: Any) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, dict):
                if item.get("type") == "text" and isinstance(item.get("text"), str):
                    parts.append(item["text"])
                elif "text" in item:
                    parts.append(str(item["text"]))
            else:
                parts.append(str(item))
        return "\n".join(parts)
    return json.dumps(content, ensure_ascii=False)


class StdioMCPClient:
    def __init__(
        self,
        command: str,
        args: list[str] | None = None,
        env: dict[str, str] | None = None,
        timeout: float = 30.0,
    ):
        if not command:
            raise MCPError("MCP stdio server requires a command.")
        full_env = os.environ.copy()
        full_env.update(env or {})
        self._proc = subprocess.Popen(
            [command, *(args or [])],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            bufsize=1,
            env=full_env,
        )
        self._responses: queue.Queue[int | dict[str, Any]] = queue.Queue()
        self._next_id = 0
        self._timeout = timeout
        threading.Thread(target=self._read, daemon=True).start()
        self.request(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "guiaagent", "version": "0.1.0"},
            },
        )
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def _send(self, message: dict[str, Any]) -> None:
        if self._proc.stdin is None:
            raise MCPError("MCP server stdin is closed.")
        self._proc.stdin.write(json.dumps(message, ensure_ascii=False) + "\n")
        self._proc.stdin.flush()

    def _read(self) -> None:
        assert self._proc.stdout is not None
        for line in self._proc.stdout:
            line = line.strip()
            if not line:
                continue
            try:
                message = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "id" in message:
                self._responses.put(message)

    def request(self, method: str, params: dict[str, Any] | None = None) -> Any:
        self._next_id += 1
        request_id = self._next_id
        self._send(
            {
                "jsonrpc": "2.0",
                "id": request_id,
                "method": method,
                "params": params or {},
            }
        )
        deadline = time.time() + self._timeout
        while time.time() < deadline:
            try:
                message = self._responses.get(timeout=0.5)
            except queue.Empty:
                if self._proc.poll() is not None:
                    raise MCPError(f"MCP server exited with code {self._proc.returncode}.")
                continue
            if isinstance(message, dict) and message.get("id") == request_id:
                if "error" in message:
                    error = message["error"]
                    raise MCPError(error.get("message", "MCP server error"))
                return message.get("result")
        raise MCPError(f"Timed out waiting for MCP method {method}.")

    def close(self) -> None:
        try:
            if self._proc.poll() is None:
                self._proc.terminate()
                self._proc.wait(timeout=3)
        except Exception:
            try:
                self._proc.kill()
            except Exception:
                pass


class HTTPMCPClient:
    def __init__(self, url: str, timeout: float = 30.0):
        if not url:
            raise MCPError("MCP HTTP server requires a URL.")
        self._url = url
        self._timeout = timeout
        self._http = httpx.Client(timeout=timeout)
        self._next_id = 0
        self.request(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "guiaagent", "version": "0.1.0"},
            },
        )
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def _post(self, payload: dict[str, Any]) -> httpx.Response:
        try:
            response = self._http.post(
                self._url,
                json=payload,
                headers={
                    "Content-Type": "application/json",
                    "Accept": "application/json, text/event-stream",
                },
            )
        except httpx.HTTPError as exc:
            raise MCPError(f"Could not reach MCP server: {exc}") from exc
        if response.status_code >= 400:
            raise MCPError(f"MCP server returned HTTP {response.status_code}: {response.text[:300]}")
        return response

    def _extract(self, response: httpx.Response, request_id: int) -> Any:
        content_type = response.headers.get("content-type", "")
        if "text/event-stream" in content_type:
            for line in response.text.splitlines():
                if not line.startswith("data:"):
                    continue
                try:
                    message = json.loads(line[5:].strip())
                except json.JSONDecodeError:
                    continue
                if message.get("id") == request_id:
                    if "error" in message:
                        raise MCPError(message["error"].get("message", "MCP server error"))
                    return message.get("result")
            raise MCPError("MCP SSE response did not contain the requested result.")

        try:
            data = response.json()
        except json.JSONDecodeError as exc:
            raise MCPError(f"Invalid MCP JSON response: {response.text[:300]}") from exc
        if "error" in data:
            raise MCPError(data["error"].get("message", "MCP server error"))
        return data.get("result")

    def request(self, method: str, params: dict[str, Any] | None = None) -> Any:
        self._next_id += 1
        request_id = self._next_id
        response = self._post(
            {
                "jsonrpc": "2.0",
                "id": request_id,
                "method": method,
                "params": params or {},
            }
        )
        return self._extract(response, request_id)

    def close(self) -> None:
        self._http.close()


class MCPClient:
    def __init__(self, server: dict[str, Any]):
        self.server = server
        self._client: StdioMCPClient | HTTPMCPClient | None = None
        if server.get("url"):
            self._client = HTTPMCPClient(str(server["url"]))
        elif server.get("command"):
            self._client = StdioMCPClient(
                str(server["command"]),
                [str(arg) for arg in (server.get("args") or [])],
                dict(server.get("env") or {}),
            )
        else:
            raise MCPError("MCP server needs a command or URL.")

    def list_tools(self) -> list[dict[str, Any]]:
        result = self._client.request("tools/list")  # type: ignore[union-attr]
        tools = result.get("tools", []) if isinstance(result, dict) else []
        return tools if isinstance(tools, list) else []

    def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> Any:
        result = self._client.request(  # type: ignore[union-attr]
            "tools/call",
            {"name": name, "arguments": arguments or {}},
        )
        if isinstance(result, dict) and "content" in result:
            return {"content": _text_from_content(result.get("content")), "structured": result.get("structuredContent")}
        return result

    def close(self) -> None:
        self._client.close()  # type: ignore[union-attr]


def connect_and_list_tools(server: dict[str, Any]) -> list[dict[str, Any]]:
    client = MCPClient(server)
    try:
        return client.list_tools()
    finally:
        client.close()