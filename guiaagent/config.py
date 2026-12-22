"""GuiaAgent configuration and secure credential handling."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import keyring

SERVICE_NAME = "guiaagent"
KEYRING_ACCOUNT = "api-key"


@dataclass
class Settings:
    provider: str = "openai-compatible"
    base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-4o-mini"
    mock: bool = True
    locale: str = "es"
    mode: str = "full"


def home_dir() -> Path:
    """Return the local GuiaAgent home.

    GUIAAGENT_HOME is useful for tests and portable installs.
    """

    return Path(os.environ.get("GUIAAGENT_HOME", Path.home() / ".guiaagent")).expanduser()


def config_path() -> Path:
    return home_dir() / "config.json"


def db_path() -> Path:
    return home_dir() / "guiaagent.db"


def _read_config() -> dict[str, Any]:
    path = config_path()
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def load_settings() -> Settings:
    raw = _read_config()
    known = Settings.__dataclass_fields__.keys()
    settings = Settings(**{k: v for k, v in raw.items() if k in known})

    # A live mode without a credential is worse than an obvious demo mode.
    if not settings.mock and not get_api_key():
        settings.mock = True
    return settings


def save_settings(settings: Settings) -> None:
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(asdict(settings), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    try:
        path.chmod(0o600)
    except OSError:
        pass


def get_api_key() -> str | None:
    try:
        return keyring.get_password(SERVICE_NAME, KEYRING_ACCOUNT) or None
    except Exception:
        return None


def set_api_key(api_key: str | None) -> None:
    try:
        if api_key:
            keyring.set_password(SERVICE_NAME, KEYRING_ACCOUNT, api_key)
        else:
            keyring.delete_password(SERVICE_NAME, KEYRING_ACCOUNT)
    except keyring.errors.PasswordDeleteError:
        pass
    except Exception as exc:
        raise RuntimeError("No se pudo guardar la clave en el almacén del sistema.") from exc


def public_settings(settings: Settings) -> dict[str, Any]:
    data = asdict(settings)
    data["has_api_key"] = bool(get_api_key())
    return data