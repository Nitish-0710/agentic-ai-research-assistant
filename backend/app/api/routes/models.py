"""Which model writes, and whether it is running."""

from __future__ import annotations

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.ai.llm import preferences
from app.api.dependencies.auth import get_current_user
from app.core.config import get_settings
from app.models.user import UserModel

router = APIRouter(prefix="/models", tags=["models"])


class ModelSettings(BaseModel):
    provider: str = "ollama"
    writer_model: str = Field(default="", max_length=100)
    coordinator_model: str = Field(default="", max_length=100)
    # write-only: a saved key is never sent back
    api_key: str = Field(default="", max_length=400)


class ModelStatus(BaseModel):
    provider: str
    writer_model: str
    coordinator_model: str
    has_api_key: bool
    ollama_running: bool
    installed_models: list[str]
    ready: bool
    message: str


def _installed(base_url: str) -> list[str] | None:
    try:
        response = httpx.get(f"{base_url.rstrip('/')}/api/tags", timeout=5.0)
        response.raise_for_status()
        return sorted(str(m["name"]) for m in response.json().get("models", []))
    except (httpx.HTTPError, ValueError, KeyError):
        return None


def current_status() -> ModelStatus:
    settings = get_settings()
    chosen = preferences.load()
    provider = chosen.get("provider") or settings.default_llm_provider.lower()
    local = provider == "ollama"
    writer = chosen.get("writer_model") or (
        settings.ollama_writer_model if local else settings.default_llm_model
    )
    coordinator = chosen.get("coordinator_model") or (
        settings.ollama_coordinator_model if local else writer
    )
    has_key = bool(
        chosen.get("api_key")
        or {"openai": settings.openai_api_key, "anthropic": settings.anthropic_api_key}.get(
            provider
        )
    )
    installed = _installed(settings.ollama_base_url)
    missing = [m for m in {writer, coordinator} if m not in (installed or [])]
    if local and installed is None:
        ready, message = False, "Ollama is not running. Start it, then check again."
    elif local and missing:
        ready, message = False, f"Not installed in Ollama: {', '.join(sorted(missing))}"
    elif local:
        ready, message = True, "The local models are ready."
    elif not has_key:
        ready, message = False, f"Add your {provider} API key."
    else:
        ready, message = True, f"A key is saved for {provider}. It is not tested here."
    return ModelStatus(
        provider=provider,
        writer_model=writer,
        coordinator_model=coordinator,
        has_api_key=has_key,
        ollama_running=installed is not None,
        installed_models=installed or [],
        ready=ready,
        message=message,
    )


@router.get("", response_model=ModelStatus)
def read_models(_: UserModel = Depends(get_current_user)) -> ModelStatus:
    return current_status()


@router.put("", response_model=ModelStatus)
def save_models(
    payload: ModelSettings, _: UserModel = Depends(get_current_user)
) -> ModelStatus:
    if payload.provider not in preferences.PROVIDERS:
        raise HTTPException(
            status_code=422,
            detail=f"Provider must be one of: {', '.join(preferences.PROVIDERS)}",
        )
    values = payload.model_dump()
    # an empty key field keeps the saved key, unless the provider changed
    saved = preferences.load()
    if not values["api_key"] and saved.get("provider") == payload.provider:
        values["api_key"] = saved.get("api_key", "")
    preferences.save(values)
    return current_status()
