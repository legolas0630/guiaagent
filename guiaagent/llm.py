"""Model client for OpenAI-compatible chat completions.

The harness intentionally talks to a plain chat-completions endpoint so the
same code works with OpenAI, OpenRouter, Groq, Ollama, or a self-hosted
gateway. JSON output is requested through a strict prompt rather than a
provider-specific response_format flag.
"""

from __future__ import annotations

import json
import re
from typing import Any

import httpx

from .config import Settings, get_api_key


class LLMError(RuntimeError):
    pass


def _snippet(text: str, limit: int = 400) -> str:
    text = text.strip().replace("\n", " ")
    return text[:limit] + ("…" if len(text) > limit else "")


def chat(
    settings: Settings,
    system: str,
    user: str,
    *,
    temperature: float = 0.2,
    max_tokens: int = 2500,
) -> str:
    if settings.mock:
        raise LLMError("Demo mode is enabled; connect a model or enable live mode.")
    api_key = get_api_key()
    if not api_key:
        raise LLMError("No API key configured. Add one in Settings or enable demo mode.")

    url = settings.base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": settings.model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    try:
        response = httpx.post(url, json=payload, headers=headers, timeout=90.0)
    except httpx.HTTPError as exc:
        raise LLMError(f"Could not reach the model provider: {exc}") from exc

    if response.status_code >= 400:
        raise LLMError(
            f"Provider returned HTTP {response.status_code}: {_snippet(response.text)}"
        )

    try:
        data = response.json()
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
        raise LLMError(f"Unexpected provider response: {_snippet(response.text)}") from exc

    if not isinstance(content, str) or not content.strip():
        raise LLMError("The model returned an empty response.")
    return content


def _loads_json(raw: str) -> dict[str, Any]:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    data = json.loads(text)
    if not isinstance(data, dict):
        raise LLMError("Expected a JSON object from the model.")
    return data


def chat_json(
    settings: Settings,
    system: str,
    user: str,
    *,
    temperature: float = 0.2,
    max_tokens: int = 2500,
) -> dict[str, Any]:
    try:
        return _loads_json(chat(settings, system, user, temperature=temperature, max_tokens=max_tokens))
    except (LLMError, json.JSONDecodeError):
        retry_user = (
            user
            + "\n\nYour previous answer was not valid JSON. Reply with exactly one JSON object and nothing else."
        )
        return _loads_json(chat(settings, system, retry_user, temperature=0, max_tokens=max_tokens))