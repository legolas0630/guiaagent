"""Exercise the real OpenAI-compatible adapter end to end.

The provider is a tiny local HTTP server speaking the chat-completions shape,
so these tests hit the real ``httpx`` path, request handling, JSON retries, and
error mapping without an API key or an external endpoint. Demo mode is not
involved: every assertion uses values only the mock provider could produce.
"""

from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import guiaagent.llm as llm_module
import guiaagent.api as api_module
from guiaagent.api import app
from guiaagent.config import Settings

EXTRACTION = {
    "client_name": "Cliente real",
    "project": "Proyecto del proveedor real",
    "deliverables": ["landing page", "blog"],
    "requirements": ["Formulario y blog"],
    "deadline": "15 de diciembre",
    "budget": "$40,000 MXN",
    "tone": "Profesional y cercano",
    "missing_info": [],
    "summary": "Resumen real.",
}

DRAFT = {
    "subject": "Propuesta para el proyecto real",
    "body": "Cuerpo del borrador real.",
    "next_steps": ["Confirmar alcance"],
    "quote": {"amount": "$40,000 MXN", "currency": "MXN", "notes": "Real."},
    "template": None,
}


class _ProviderHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt: str, *args: object) -> None:
        pass

    def _send(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:  # noqa: N802 - http.server API
        length = int(self.headers.get("content-length") or 0)
        try:
            request = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            self._send(400, {"error": "malformed request body"})
            return

        messages = request.get("messages") or []
        user = next(
            (
                message.get("content") or ""
                for message in reversed(messages)
                if message.get("role") == "user"
            ),
            "",
        )
        is_draft = "EXTRACTION:" in user
        has_tool_result = any(message.get("role") == "tool" for message in messages)
        request_log = {
            "path": self.path,
            "model": request.get("model"),
            "authorization": self.headers.get("authorization"),
            "has_tools": "tools" in request,
            "temperature": request.get("temperature"),
            "tool_calls": False,
            "user": user,
            "status": 200,
        }

        if self.server.mode == "http_error":  # type: ignore[attr-defined]
            self._send(500, {"error": {"message": "provider exploded"}})
            return

        if self.server.mode == "slow":  # type: ignore[attr-defined]
            # Hold the response open past a shortened client timeout so the
            # test exercises the real read-timeout path, not a stubbed error.
            self.server.requests.append(request_log)  # type: ignore[attr-defined]
            time.sleep(0.8)
            return

        if request.get("tools") and not has_tool_result:
            self.server.requests.append({**request_log, "tool_calls": True})
            self._send(
                200,
                {
                    "id": "chatcmpl-mock-tool",
                    "object": "chat.completion",
                    "created": 0,
                    "model": request.get("model"),
                    "choices": [
                        {
                            "index": 0,
                            "message": {
                                "role": "assistant",
                                "content": None,
                                "tool_calls": [
                                    {
                                        "id": "call_1",
                                        "type": "function",
                                        "function": {
                                            "name": "guia_read_file",
                                            "arguments": json.dumps({"path": "brief.txt"}),
                                        },
                                    }
                                ],
                            },
                            "finish_reason": "tool_calls",
                        }
                    ],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
                },
            )
            return

        if has_tool_result:
            content = "Final answer from mock provider."
        else:
            content = json.dumps(DRAFT if is_draft else EXTRACTION)
        if self.server.mode == "empty":  # type: ignore[attr-defined]
            content = ""
        elif self.server.mode == "malformed_always":  # type: ignore[attr-defined]
            content = "this is not JSON"
        elif self.server.mode == "malformed_once" and not self.server.retried:  # type: ignore[attr-defined]
            self.server.retried = True  # type: ignore[attr-defined]
            content = "this is not JSON"

        self.server.requests.append(request_log)
        self._send(
            200,
            {
                "id": "chatcmpl-mock",
                "object": "chat.completion",
                "created": 0,
                "model": request.get("model"),
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": content},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
            },
        )


@pytest.fixture()
def provider():
    server = ThreadingHTTPServer(("127.0.0.1", 0), _ProviderHandler)
    server.mode = "ok"  # type: ignore[attr-defined]
    server.requests = []  # type: ignore[attr-defined]
    server.retried = False  # type: ignore[attr-defined]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


@pytest.fixture()
def client(tmp_path: Path, monkeypatch, provider) -> TestClient:
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    monkeypatch.setattr(
        api_module,
        "load_settings",
        lambda: Settings(
            base_url=f"http://127.0.0.1:{provider.server_port}/v1",
            model="mock-model",
            mock=False,
            locale="es",
            mode="full",
        ),
    )
    monkeypatch.setattr(llm_module, "get_api_key", lambda: "test-key")
    with TestClient(app) as test_client:
        yield test_client


def _sample() -> str:
    return (
        "Necesito una landing page para mi estudio de arquitectura, con formulario y blog. "
        "Quiero publicarla para la semana del 15 de diciembre. "
        "Presupuesto aproximado de $40,000 MXN."
    )


def test_real_provider_session_end_to_end(client, provider):
    response = client.post("/api/sessions", json={"input_text": _sample(), "locale": "es"})

    assert response.status_code == 200, response.text
    session = response.json()
    assert session["status"] == "ready"
    assert session["extraction"]["project"] == "Proyecto del proveedor real"
    assert session["extraction"]["client_name"] == "Cliente real"
    assert session["draft"]["body"] == "Cuerpo del borrador real."
    assert len(provider.requests) == 2

    first, second = provider.requests
    assert first["path"] == "/v1/chat/completions"
    assert first["model"] == "mock-model"
    assert first["authorization"] == "Bearer test-key"
    assert first["has_tools"] is False
    assert "EXTRACTION:" not in first["user"]
    assert "EXTRACTION:" in second["user"]
    assert "Proyecto del proveedor real" in second["user"]


def test_local_provider_end_to_end_without_api_key(tmp_path, monkeypatch, provider):
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    local = f"http://127.0.0.1:{provider.server_port}/v1"
    monkeypatch.setattr(
        api_module,
        "load_settings",
        lambda: Settings(
            base_url=local,
            model="mock-model",
            mock=False,
            locale="es",
            mode="full",
        ),
    )
    monkeypatch.setattr(llm_module, "get_api_key", lambda: None)

    with TestClient(app) as client:
        saved = client.put(
            "/api/settings",
            json={
                "base_url": local,
                "model": "mock-model",
                "mock": False,
                "locale": "es",
                "mode": "full",
            },
        )
        assert saved.status_code == 200, saved.text
        assert saved.json()["local_model"] is True
        assert saved.json()["api_key_required"] is False

        response = client.post("/api/sessions", json={"input_text": _sample()})
        assert response.status_code == 200, response.text
        assert response.json()["draft"]["body"] == "Cuerpo del borrador real."
        assert provider.requests
        assert all(request.get("authorization") is None for request in provider.requests)


def test_remote_settings_still_require_api_key(tmp_path, monkeypatch):
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    monkeypatch.setattr(api_module, "get_api_key", lambda: None)

    with TestClient(app) as client:
        response = client.put(
            "/api/settings",
            json={
                "base_url": "https://api.openai.com/v1",
                "model": "gpt-4o-mini",
                "mock": False,
                "locale": "es",
                "mode": "full",
            },
        )
        assert response.status_code == 400
        assert "API key" in response.json()["detail"]


def test_real_provider_http_error_returns_502_and_marks_session_error(client, provider):
    provider.mode = "http_error"

    response = client.post("/api/sessions", json={"input_text": _sample()})

    assert response.status_code == 502
    assert "HTTP 500" in response.json()["detail"]
    sessions = client.get("/api/sessions").json()
    assert any(session["status"] == "error" for session in sessions)


def test_real_provider_retries_invalid_json_once(client, provider):
    provider.mode = "malformed_once"

    response = client.post("/api/sessions", json={"input_text": _sample()})

    assert response.status_code == 200, response.text
    assert response.json()["draft"]["body"] == "Cuerpo del borrador real."
    # One malformed extraction, its retry, then the draft.
    assert len(provider.requests) == 3
    assert all(request["status"] == 200 for request in provider.requests)


def test_real_provider_empty_content_returns_502(client, provider):
    provider.mode = "empty"

    response = client.post("/api/sessions", json={"input_text": _sample()})

    assert response.status_code == 502
    assert "empty response" in response.json()["detail"].lower()


def test_real_provider_settings_test_uses_http(client, provider):
    response = client.post("/api/settings/test")

    assert response.status_code == 200
    assert response.json()["ok"] is True
    assert len(provider.requests) == 1
    assert provider.requests[0]["authorization"] == "Bearer test-key"


def test_real_provider_agent_tool_loop(client, provider, tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "brief.txt").write_text("Muestra real para la herramienta.", encoding="utf-8")

    created = client.post(
        "/api/agents",
        json={
            "name": "Real Reader",
            "description": "Reads the real brief.",
            "system_prompt": "Read the brief and answer.",
            "tools": ["guia_read_file"],
        },
    )
    assert created.status_code == 200
    agent = created.json()

    response = client.post(
        f"/api/agents/{agent['id']}/run",
        json={
            "message": "Read the brief and answer.",
            "workspace_root": str(workspace),
            "allow_writes": False,
        },
    )

    assert response.status_code == 200, response.text
    data = response.json()
    assert data["status"] == "completed"
    assert data["response"] == "Final answer from mock provider."
    assert any(item.get("role") == "tool" for item in data["transcript"])
    assert len(provider.requests) == 2
    assert provider.requests[0]["has_tools"] is True
    assert provider.requests[0]["tool_calls"] is True


def test_real_provider_malformed_json_twice_returns_clear_502(client, provider):
    provider.mode = "malformed_always"

    response = client.post("/api/sessions", json={"input_text": _sample()})

    assert response.status_code == 502
    detail = response.json()["detail"]
    assert "did not return valid JSON after one retry" in detail
    # The raw json error must not leak to the UI.
    assert "Expecting value" not in detail
    # One malformed extraction, its temperature-0 retry; the draft never runs.
    assert len(provider.requests) == 2
    assert provider.requests[0]["temperature"] == 0.2
    assert provider.requests[1]["temperature"] == 0
    assert "not valid JSON" in provider.requests[1]["user"]
    sessions = client.get("/api/sessions").json()
    assert any(session["status"] == "error" for session in sessions)


def test_real_provider_timeout_returns_502_without_retry(client, provider, monkeypatch):
    provider.mode = "slow"
    monkeypatch.setattr(llm_module, "REQUEST_TIMEOUT", 0.3)

    response = client.post("/api/sessions", json={"input_text": _sample()})

    assert response.status_code == 502
    assert "Could not reach the model provider" in response.json()["detail"]
    # A transport failure is not retried; only malformed JSON is.
    assert len(provider.requests) == 1
