"""The model the owner chose on the settings screen, kept on this machine."""

from __future__ import annotations

import json
from pathlib import Path

from app.core import config

PROVIDERS = ("ollama", "openai", "anthropic")
_KEYS = ("provider", "writer_model", "coordinator_model", "api_key")


def _path() -> Path:
    return config.APP_DATA_DIR / "model_settings.json"


def load() -> dict[str, str]:
    try:
        data = json.loads(_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: str(data[k]) for k in _KEYS if data.get(k)}


def save(values: dict[str, str]) -> dict[str, str]:
    kept = {k: v.strip() for k, v in values.items() if k in _KEYS and v and v.strip()}
    _path().parent.mkdir(parents=True, exist_ok=True)
    _path().write_text(json.dumps(kept), encoding="utf-8")
    return kept
