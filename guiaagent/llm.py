"""Model client for OpenAI-compatible chat completions.

The harness intentionally talks to a plain chat-completions endpoint so the
same code works with OpenAI, OpenRouter, Groq, Ollama, or a self-hosted
gateway. JSON output is requested through a strict prompt rather than a
provider-specific response_format flag.
"""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
import json
import re
from typing import Any, Iterator

import httpx

from .config import Settings, get_api_key, is_local_base_url


class LLMError(RuntimeError):
    pass


#: Per-request budget for the provider. Kept named so tests can shorten it and
#: so a hung endpoint can never pin the UI request open indefinitely.
REQUEST_TIMEOUT = 90.0

_API_KEY_OVERRIDE: ContextVar[str | None] = ContextVar("guiaagent_api_key_override", default=None)
_USE_API_KEY_OVERRIDE: ContextVar[bool] = ContextVar("guiaagent_use_api_key_override", default=False)
_TIMEOUT_OVERRIDE: ContextVar[float | None] = ContextVar("guiaagent_timeout_override", default=None)


@contextmanager
def override_api_key(api_key: str | None) -> Iterator[None]:
    """Temporarily override the API key within the current execution context."""

    use_token = _USE_API_KEY_OVERRIDE.set(True)
    key_token = _API_KEY_OVERRIDE.set(api_key)
    try:
        yield
    finally:
        _API_KEY_OVERRIDE.reset(key_token)
        _USE_API_KEY_OVERRIDE.reset(use_token)


@contextmanager
def override_timeout(timeout: float | None) -> Iterator[None]:
    """Temporarily override the HTTP timeout within the current execution context."""

    token = _TIMEOUT_OVERRIDE.set(timeout)
    try:
        yield
    finally:
        _TIMEOUT_OVERRIDE.reset(token)


def _snippet(text: str, limit: int = 400) -> str:
    text = text.strip().replace("\n", " ")
    return text[:limit] + ("…" if len(text) > limit else "")


def _post_chat(
    settings: Settings,
    messages: list[dict[str, Any]],
    *,
    tools: list[dict[str, Any]] | None = None,
    temperature: float = 0.2,
    max_tokens: int = 2500,
) -> tuple[str, list[dict[str, Any]]]:
    if settings.mock:
        raise LLMError("Demo mode is enabled; connect a model or enable live mode.")
    api_key = _API_KEY_OVERRIDE.get() if _USE_API_KEY_OVERRIDE.get() else get_api_key()
    if not api_key and not is_local_base_url(settings.base_url):
        raise LLMError(
            "No API key configured. Add one in Settings, use a local "
            "localhost/127.0.0.1 endpoint without a key, or enable demo mode."
        )

    url = settings.base_url.rstrip("/") + "/chat/completions"
    payload: dict[str, Any] = {
        "model": settings.model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    timeout = _TIMEOUT_OVERRIDE.get()
    effective_timeout = REQUEST_TIMEOUT if timeout is None else timeout

    try:
        response = httpx.post(
            url, json=payload, headers=headers, timeout=effective_timeout
        )
    except httpx.HTTPError as exc:
        raise LLMError(f"Could not reach the model provider: {exc}") from exc

    if response.status_code >= 400:
        raise LLMError(
            f"Provider returned HTTP {response.status_code}: {_snippet(response.text)}"
        )

    try:
        data = response.json()
        message = data["choices"][0]["message"]
        content = message.get("content") or ""
        tool_calls = message.get("tool_calls") or []
    except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
        raise LLMError(f"Unexpected provider response: {_snippet(response.text)}") from exc

    if not isinstance(content, str):
        content = str(content)
    if not isinstance(tool_calls, list):
        tool_calls = []
    return content, tool_calls


def chat(
    settings: Settings,
    system: str,
    user: str,
    *,
    temperature: float = 0.2,
    max_tokens: int = 2500,
) -> str:
    content, _ = _post_chat(
        settings,
        [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=temperature,
        max_tokens=max_tokens,
    )
    if not content.strip():
        raise LLMError("The model returned an empty response.")
    return content


def chat_tool_call(
    settings: Settings,
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]],
    *,
    temperature: float = 0.2,
    max_tokens: int = 2500,
) -> tuple[str, list[dict[str, Any]]]:
    return _post_chat(
        settings,
        messages,
        tools=tools,
        temperature=temperature,
        max_tokens=max_tokens,
    )


def _loads_json(raw: str) -> dict[str, Any]:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    data = json.loads(text)
    if not isinstance(data, dict):
        raise LLMError("Expected a JSON object from the model.")
    return data


def _json_object(
    settings: Settings,
    system: str,
    user: str,
    *,
    temperature: float = 0.2,
    max_tokens: int = 2500,
) -> dict[str, Any] | None:
    """One chat attempt parsed as a JSON object, or None if the body is not JSON.

    Only malformed bodies are retryable. Provider errors and empty answers are
    raised as-is: retrying them would just repeat the failure or the wait.
    """
    try:
        return _loads_json(chat(settings, system, user, temperature=temperature, max_tokens=max_tokens))
    except json.JSONDecodeError:
        return None


def chat_json(
    settings: Settings,
    system: str,
    user: str,
    *,
    temperature: float = 0.2,
    max_tokens: int = 2500,
) -> dict[str, Any]:
    data = _json_object(settings, system, user, temperature=temperature, max_tokens=max_tokens)
    if data is not None:
        return data
    retry_user = (
        user
        + "\n\nYour previous answer was not valid JSON. Reply with exactly one JSON object and nothing else."
    )
    data = _json_object(settings, system, retry_user, temperature=0, max_tokens=max_tokens)
    if data is None:
        raise LLMError("The model did not return valid JSON after one retry.")
    return data