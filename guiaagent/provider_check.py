"""Scripted live-provider verification for OpenAI-compatible endpoints.

Exercises the real HTTP adapter across extraction, drafting, tool calling,
auth-error mapping, and optional timeout enforcement without modifying the
user's saved settings or OS keyring.
"""

from __future__ import annotations

import json
import time
from dataclasses import replace
from typing import Any

from .config import Settings, is_local_base_url
from .llm import LLMError, chat, chat_tool_call, override_api_key, override_timeout
from .tools import tool_api_schemas
from .workflow import build_draft, extract

SAMPLE_PROMPT = {
    "es": (
        "Necesito una landing page para mi estudio de arquitectura, con formulario "
        "de contacto. Presupuesto aproximado de $35,000 MXN para el 15 de diciembre."
    ),
    "en": (
        "I need a landing page for my architecture studio with a contact form. "
        "Approximate budget is $2,500 USD by December 15."
    ),
}

_READ_TOOL_SCHEMA = [
    schema for schema in tool_api_schemas() if schema["function"]["name"] == "guia_read_file"
]


def _timed(fn) -> tuple[int, Any, Exception | None]:
    started = time.perf_counter()
    try:
        value = fn()
        return int((time.perf_counter() - started) * 1000), value, None
    except Exception as exc:  # noqa: BLE001
        return int((time.perf_counter() - started) * 1000), None, exc


def run_provider_check(
    settings: Settings,
    *,
    api_key: str | None = None,
    locale: str = "es",
    timeout: float | None = None,
    check_auth_error: bool = True,
    force_auth_error: bool = False,
    check_timeout: bool = False,
    timeout_probe: float = 0.001,
) -> dict[str, Any]:
    """Run live-provider checks and return a structured report."""

    lang = "es" if locale.lower().startswith("es") else "en"
    live_settings = replace(settings, mock=False, locale=lang)
    local_model = is_local_base_url(live_settings.base_url)
    checks: list[dict[str, Any]] = []
    extraction: dict[str, Any] | None = None

    def _run_with_auth(fn):
        if api_key is not None or local_model:
            with override_api_key(api_key), override_timeout(timeout):
                return fn()
        with override_timeout(timeout):
            return fn()

    # 1. Extraction (JSON contract)
    duration, result, err = _timed(
        lambda: _run_with_auth(lambda: extract(live_settings, SAMPLE_PROMPT[lang], lang))
    )
    if err is not None:
        checks.append(
            {
                "id": "extraction",
                "status": "fail",
                "duration_ms": duration,
                "detail": str(err),
            }
        )
    elif not isinstance(result, dict) or not result.get("project"):
        checks.append(
            {
                "id": "extraction",
                "status": "fail",
                "duration_ms": duration,
                "detail": "Extraction response did not include a non-empty 'project'.",
            }
        )
    else:
        extraction = result
        checks.append(
            {
                "id": "extraction",
                "status": "pass",
                "duration_ms": duration,
                "detail": f"Extracted project '{result.get('project')}' with {len(result.get('deliverables') or [])} deliverable(s).",
            }
        )

    # 2. Draft (JSON contract using extraction)
    if extraction is None:
        checks.append(
            {
                "id": "draft",
                "status": "skipped",
                "duration_ms": 0,
                "detail": "Skipped because extraction failed.",
            }
        )
    else:
        duration, draft_result, err = _timed(
            lambda: _run_with_auth(lambda: build_draft(live_settings, extraction, lang))
        )
        if err is not None:
            checks.append(
                {
                    "id": "draft",
                    "status": "fail",
                    "duration_ms": duration,
                    "detail": str(err),
                }
            )
        elif not isinstance(draft_result, dict) or not str(draft_result.get("body") or "").strip():
            checks.append(
                {
                    "id": "draft",
                    "status": "fail",
                    "duration_ms": duration,
                    "detail": "Draft response did not include a non-empty 'body'.",
                }
            )
        else:
            checks.append(
                {
                    "id": "draft",
                    "status": "pass",
                    "duration_ms": duration,
                    "detail": f"Generated draft '{draft_result.get('subject') or '(no subject)'}'.",
                }
            )

    # 3. Tool-calling roundtrip
    def _run_tool_roundtrip() -> str:
        messages: list[dict[str, Any]] = [
            {
                "role": "system",
                "content": "You have access to guia_read_file. Use it when asked to inspect a file.",
            },
            {
                "role": "user",
                "content": "Read brief.txt using guia_read_file and summarize it in one sentence.",
            },
        ]
        content, tool_calls = chat_tool_call(
            live_settings, messages, _READ_TOOL_SCHEMA, max_tokens=400
        )
        if tool_calls:
            call = tool_calls[0]
            call_id = call.get("id") or "call_1"
            messages.append(
                {
                    "role": "assistant",
                    "content": content or None,
                    "tool_calls": [call],
                }
            )
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call_id,
                    "content": json.dumps(
                        {
                            "ok": True,
                            "result": {
                                "path": "brief.txt",
                                "content": "Landing page budget: $35,000 MXN.",
                            },
                        }
                    ),
                }
            )
            final_text, _ = chat_tool_call(
                live_settings, messages, _READ_TOOL_SCHEMA, max_tokens=300
            )
            if not final_text.strip():
                raise LLMError("Model returned empty answer after tool result.")
            return f"Tool call '{call.get('function', {}).get('name')}' executed and finalized."
        if not content.strip():
            raise LLMError("Model returned neither tool calls nor text.")
        return "Provider answered without emitting a tool call."

    duration, tool_detail, err = _timed(lambda: _run_with_auth(_run_tool_roundtrip))
    if err is not None:
        checks.append(
            {
                "id": "tool_call",
                "status": "fail",
                "duration_ms": duration,
                "detail": str(err),
            }
        )
    else:
        checks.append(
            {
                "id": "tool_call",
                "status": "pass",
                "duration_ms": duration,
                "detail": str(tool_detail),
            }
        )

    # 4. Auth error mapping check
    if check_auth_error:
        if local_model and not force_auth_error:
            checks.append(
                {
                    "id": "auth_error",
                    "status": "skipped",
                    "duration_ms": 0,
                    "detail": "Skipped for keyless local endpoint (pass force_auth_error to check).",
                }
            )
        else:
            def _probe_bad_key() -> None:
                with override_api_key("guiaagent-invalid-key-probe"), override_timeout(timeout):
                    chat(live_settings, "Reply with OK.", "ping", max_tokens=16)

            duration, _, err = _timed(_probe_bad_key)
            if isinstance(err, LLMError) and ("401" in str(err) or "403" in str(err)):
                checks.append(
                    {
                        "id": "auth_error",
                        "status": "pass",
                        "duration_ms": duration,
                        "detail": "Invalid key mapped cleanly to LLMError (HTTP 401/403).",
                    }
                )
            elif err is None:
                checks.append(
                    {
                        "id": "auth_error",
                        "status": "fail",
                        "duration_ms": duration,
                        "detail": "Endpoint accepted an invalid API key.",
                    }
                )
            else:
                checks.append(
                    {
                        "id": "auth_error",
                        "status": "fail",
                        "duration_ms": duration,
                        "detail": f"Unexpected error for invalid key: {err}",
                    }
                )

    # 5. Optional timeout enforcement check
    if check_timeout:
        def _probe_timeout() -> None:
            if api_key is not None or local_model:
                with override_api_key(api_key), override_timeout(timeout_probe):
                    chat(live_settings, "Reply with OK.", "ping", max_tokens=16)
            else:
                with override_timeout(timeout_probe):
                    chat(live_settings, "Reply with OK.", "ping", max_tokens=16)

        duration, _, err = _timed(_probe_timeout)
        if isinstance(err, LLMError) and "Could not reach the model provider" in str(err):
            checks.append(
                {
                    "id": "timeout",
                    "status": "pass",
                    "duration_ms": duration,
                    "detail": f"Cut off cleanly at {timeout_probe}s timeout.",
                }
            )
        elif err is None:
            checks.append(
                {
                    "id": "timeout",
                    "status": "fail",
                    "duration_ms": duration,
                    "detail": f"Request completed before {timeout_probe}s timeout probe.",
                }
            )
        else:
            checks.append(
                {
                    "id": "timeout",
                    "status": "fail",
                    "duration_ms": duration,
                    "detail": f"Unexpected timeout probe error: {err}",
                }
            )

    passed = sum(1 for item in checks if item["status"] == "pass")
    failed = sum(1 for item in checks if item["status"] == "fail")
    skipped = sum(1 for item in checks if item["status"] == "skipped")
    return {
        "base_url": live_settings.base_url,
        "model": live_settings.model,
        "local_model": local_model,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "total": len(checks),
        "ok": failed == 0,
        "checks": checks,
    }
