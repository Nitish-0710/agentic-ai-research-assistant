"""Standalone sidecar entrypoint for PyInstaller + Tauri desktop packaging."""

import multiprocessing
import os
import sys

import uvicorn

# Ensure embedded SQLite DB is used when running as a standalone desktop sidecar
os.environ.setdefault("USE_EMBEDDED_DB", "1")

from app.core.config import get_settings  # noqa: E402
from app.main import app  # noqa: E402


def main() -> None:
    multiprocessing.freeze_support()
    settings = get_settings()
    uvicorn.run(
        app,
        host=settings.backend_host,
        port=settings.backend_port,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()
