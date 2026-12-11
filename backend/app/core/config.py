from __future__ import annotations

import os
import secrets
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

if getattr(sys, "frozen", False):
    PROJECT_ROOT = Path(sys.executable).resolve().parent
else:
    PROJECT_ROOT = Path(__file__).resolve().parents[3]

APP_DATA_DIR = Path(
    os.getenv("APP_DATA_DIR") or (Path.home() / ".agentic_research")
).resolve()
DEFAULT_ENV_FILE = PROJECT_ROOT / ".env"


def _load_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip("\"'")

    return values


def _get_env(name: str, default: str, env_file_values: dict[str, str]) -> str:
    return os.getenv(name) or env_file_values.get(name) or default


def _get_bool_env(name: str, default: bool, env_file_values: dict[str, str]) -> bool:
    value = _get_env(name, str(default), env_file_values).lower()
    return value in {"1", "true", "yes", "on"}


def _local_secret() -> str:
    """A signing key made on first start and kept on this machine only."""
    path = APP_DATA_DIR / "jwt_secret"
    if not path.exists():
        APP_DATA_DIR.mkdir(parents=True, exist_ok=True)
        path.write_text(secrets.token_urlsafe(48), encoding="utf-8")
    return path.read_text(encoding="utf-8").strip()


@dataclass(frozen=True)
class Settings:
    app_name: str
    app_env: str
    app_debug: bool
    log_level: str
    backend_host: str
    backend_port: int
    api_v1_prefix: str
    database_url: str
    research_workspace_root: Path
    chroma_persist_directory: Path
    openai_api_key: str
    anthropic_api_key: str
    semantic_scholar_api_key: str
    default_llm_provider: str
    default_llm_model: str
    llm_temperature: float
    ollama_base_url: str
    ollama_coordinator_model: str
    ollama_writer_model: str
    ollama_num_ctx: int
    jwt_secret_key: str
    jwt_algorithm: str
    access_token_expire_minutes: int


@lru_cache
def get_settings() -> Settings:
    env_file_values = _load_env_file(DEFAULT_ENV_FILE)
    default_db_url = (
        f"sqlite:///{(APP_DATA_DIR / 'research.db').as_posix()}"
        if getattr(sys, "frozen", False) or os.getenv("USE_EMBEDDED_DB") == "1"
        else "postgresql+psycopg://postgres:postgres@localhost:5432/agentic_research"
    )
    default_ws_root = (
        str(APP_DATA_DIR / "research-workspace")
        if getattr(sys, "frozen", False)
        else "./research-workspace"
    )
    default_chroma_dir = (
        str(APP_DATA_DIR / "chroma")
        if getattr(sys, "frozen", False)
        else "./.local/chroma"
    )

    return Settings(
        app_name=_get_env("APP_NAME", "Agentic AI Research Assistant", env_file_values),
        app_env=_get_env("APP_ENV", "development", env_file_values),
        app_debug=_get_bool_env("APP_DEBUG", False, env_file_values),
        log_level=_get_env("LOG_LEVEL", "INFO", env_file_values).upper(),
        backend_host=_get_env("BACKEND_HOST", "127.0.0.1", env_file_values),
        backend_port=int(_get_env("BACKEND_PORT", "8000", env_file_values)),
        api_v1_prefix=_get_env("API_V1_PREFIX", "/api/v1", env_file_values),
        database_url=_get_env("DATABASE_URL", default_db_url, env_file_values),
        research_workspace_root=Path(
            _get_env("RESEARCH_WORKSPACE_ROOT", default_ws_root, env_file_values)
        ),
        chroma_persist_directory=Path(
            _get_env("CHROMA_PERSIST_DIRECTORY", default_chroma_dir, env_file_values)
        ),
        openai_api_key=_get_env("OPENAI_API_KEY", "", env_file_values),
        anthropic_api_key=_get_env("ANTHROPIC_API_KEY", "", env_file_values),
        semantic_scholar_api_key=_get_env(
            "SEMANTIC_SCHOLAR_API_KEY", "", env_file_values
        ),
        default_llm_provider=_get_env(
            "DEFAULT_LLM_PROVIDER", "ollama", env_file_values
        ),
        default_llm_model=_get_env("DEFAULT_LLM_MODEL", "llama3.1:8b", env_file_values),
        llm_temperature=float(_get_env("LLM_TEMPERATURE", "0.0", env_file_values)),
        ollama_base_url=_get_env(
            # "localhost" takes seconds to resolve on some Windows machines
            "OLLAMA_BASE_URL", "http://127.0.0.1:11434", env_file_values
        ),
        ollama_coordinator_model=_get_env(
            "OLLAMA_COORDINATOR_MODEL", "qwen3.5:4b", env_file_values
        ),
        ollama_writer_model=_get_env(
            "OLLAMA_WRITER_MODEL", "llama3.1:8b", env_file_values
        ),
        ollama_num_ctx=int(_get_env("OLLAMA_NUM_CTX", "4096", env_file_values)),
        jwt_secret_key=_get_env(
            "JWT_SECRET_KEY",
            _get_env("SECRET_KEY", "", env_file_values),
            env_file_values,
        )
        or _local_secret(),
        jwt_algorithm=_get_env("JWT_ALGORITHM", "HS256", env_file_values),
        access_token_expire_minutes=int(
            _get_env("ACCESS_TOKEN_EXPIRE_MINUTES", "60", env_file_values)
        ),
    )
