"""Tests for scripted live-provider verification (`guiaagent check-provider`)."""

from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from guiaagent.cli import build_parser
from guiaagent.config import Settings
from guiaagent.provider_check import run_provider_check


EXTRACTION_PAYLOAD = {
    "client_name": "Estudio Norte",
    "project": "Landing page para estudio",
    "deliverables": ["landing page", "formulario de contacto"],
    "requirements": ["Responsive", "Formulario"],
    "deadline": "15 de diciembre",
    "budget": "$35,000 MXN",
    "tone": "Profesional",
    "missing_info": [],
    "summary": "Landing page con formulario.",
}

DRAFT_PAYLOAD = {
    "subject": "Propuesta para landing page",
    "body": "Hola, comparto la propuesta para la landing page.",
    "next_steps": ["Confirmar alcance"],
    "quote": {"amount": "$35,000 MXN", "currency": "MXN", "notes": "Estimado inicial."},
    "template": None,
}


class _CheckProviderHandler(BaseHTTPRequestHandler):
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

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("content-length") or 0)
        request = json.loads(self.rfile.read(length) or b"{}")
        auth = self.headers.get("authorization")
        self.server.requests.append({"auth": auth, "model": request.get("model")})  # type: ignore[attr-defined]

        if self.server.require_key and auth != f"Bearer {self.server.require_key}":  # type: ignore[attr-defined]
            self._send(401, {"error": {"message": "Invalid API key"}})
            return

        if self.server.delay_seconds > 0:  # type: ignore[attr-defined]
            time.sleep(self.server.delay_seconds)  # type: ignore[attr-defined]

        messages = request.get("messages") or []
        user = next(
            (m.get("content") or "" for m in reversed(messages) if m.get("role") == "user"),
            "",
        )
        has_tool_result = any(m.get("role") == "tool" for m in messages)

        if request.get("tools") and not has_tool_result:
            self._send(
                200,
                {
                    "id": "chatcmpl-tool",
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
                                        "id": "call_check_1",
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
                },
            )
            return

        if has_tool_result:
            content = "Resumen del archivo brief.txt verificado."
        elif "EXTRACTION:" in user:
            content = json.dumps(DRAFT_PAYLOAD, ensure_ascii=False)
        else:
            content = json.dumps(EXTRACTION_PAYLOAD, ensure_ascii=False)

        self._send(
            200,
            {
                "id": "chatcmpl-ok",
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
            },
        )


@pytest.fixture()
def fake_provider():
    server = ThreadingHTTPServer(("127.0.0.1", 0), _CheckProviderHandler)
    server.requests = []  # type: ignore[attr-defined]
    server.require_key = None  # type: ignore[attr-defined]
    server.delay_seconds = 0.0  # type: ignore[attr-defined]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server, f"http://127.0.0.1:{server.server_port}/v1"
    finally:
        server.shutdown()
        server.server_close()


def test_provider_check_passes_all_core_checks_against_endpoint(fake_provider):
    server, base_url = fake_provider
    server.require_key = "sk-live-secret"
    settings = Settings(base_url=base_url, model="gpt-4o-mini", mock=False)

    report = run_provider_check(
        settings,
        api_key="sk-live-secret",
        check_auth_error=True,
        force_auth_error=True,
    )

    assert report["ok"] is True
    assert report["failed"] == 0
    by_id = {item["id"]: item for item in report["checks"]}
    assert by_id["extraction"]["status"] == "pass"
    assert by_id["draft"]["status"] == "pass"
    assert by_id["tool_call"]["status"] == "pass"
    assert by_id["auth_error"]["status"] == "pass"
    assert "sk-live-secret" not in json.dumps(report)


def test_provider_check_skips_auth_error_on_keyless_local_endpoint(fake_provider):
    _server, base_url = fake_provider
    settings = Settings(base_url=base_url, model="llama3.2", mock=False)

    report = run_provider_check(settings, api_key=None, check_auth_error=True)

    assert report["ok"] is True
    assert report["local_model"] is True
    by_id = {item["id"]: item for item in report["checks"]}
    assert by_id["auth_error"]["status"] == "skipped"


def test_provider_check_verifies_timeout_handling(fake_provider):
    server, base_url = fake_provider
    server.delay_seconds = 0.25
    settings = Settings(base_url=base_url, model="gpt-4o-mini", mock=False)

    report = run_provider_check(
        settings,
        api_key=None,
        check_auth_error=False,
        check_timeout=True,
        timeout=1.0,
        timeout_probe=0.05,
    )

    assert report["ok"] is True
    by_id = {item["id"]: item for item in report["checks"]}
    assert by_id["timeout"]["status"] == "pass"


def test_provider_check_reports_failure_on_bad_key(fake_provider):
    server, base_url = fake_provider
    server.require_key = "sk-correct"
    settings = Settings(base_url=base_url, model="gpt-4o-mini", mock=False)

    report = run_provider_check(settings, api_key="sk-wrong", check_auth_error=False)

    assert report["ok"] is False
    assert report["failed"] >= 1
    by_id = {item["id"]: item for item in report["checks"]}
    assert by_id["extraction"]["status"] == "fail"
    assert "401" in by_id["extraction"]["detail"]


def test_cli_check_provider_json_exit_code(fake_provider, monkeypatch, capsys):
    server, base_url = fake_provider
    server.require_key = "sk-env-secret"
    monkeypatch.setenv("TEST_PROVIDER_KEY", "sk-env-secret")

    parser = build_parser()
    args = parser.parse_args(
        [
            "check-provider",
            "--base-url",
            base_url,
            "--model",
            "gpt-4o-mini",
            "--api-key-env",
            "TEST_PROVIDER_KEY",
            "--json",
        ]
    )
    code = args.func(args)
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert "sk-env-secret" not in json.dumps(payload)
