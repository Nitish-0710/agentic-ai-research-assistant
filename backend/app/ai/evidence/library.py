"""Pages of the owner's own PDFs, so they can be cited with a page number."""

from __future__ import annotations

import logging
import os
import re
from pathlib import Path
from typing import Any

from app.ai.export.service import EXPORT_DIR

logger = logging.getLogger(__name__)

MAX_FILES = 25
MAX_BYTES = 30 * 1024 * 1024
MAX_PAGES_PER_FILE = 60
_SKIP = {EXPORT_DIR, "node_modules", "__pycache__", "venv", "dist", "build", "target"}
_WORD = re.compile(r"[a-z][a-z\-]{3,}")


def _pdfs(root: Path) -> list[Path]:
    found: list[Path] = []
    for folder, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in _SKIP and not d.startswith("."))
        for name in sorted(names):
            path = Path(folder) / name
            if name.lower().endswith(".pdf") and not path.is_symlink():
                found.append(path)
                if len(found) >= MAX_FILES:
                    return found
    return found


def _pages(path: Path) -> list[str]:
    import pymupdf

    with pymupdf.open(path) as document:
        return [
            " ".join(page.get_text().split())
            for page in list(document)[:MAX_PAGES_PER_FILE]
        ]


def read_library(root: str, topic: str, limit: int = 6) -> list[dict[str, Any]]:
    """The pages closest to the topic: ``{file, page, text}``, two per file at most."""
    if not root or not Path(root).is_dir():
        return []
    wanted = set(_WORD.findall(topic.lower()))
    scored: list[tuple[float, str, int, str]] = []
    for path in _pdfs(Path(root)):
        try:
            if path.stat().st_size > MAX_BYTES:
                continue
            pages = _pages(path)
        except Exception as exc:  # a damaged or locked PDF must not end the search
            logger.warning("Could not read %s: %s", path.name, exc)
            continue
        name = path.relative_to(root).as_posix()
        for number, text in enumerate(pages, start=1):
            if len(text) < 200 or text[:12].lower().startswith("references"):
                continue
            overlap = len(wanted & set(_WORD.findall(text.lower())))
            if overlap:
                # the first page carries the abstract, which says what was found
                scored.append((overlap + (0.5 if number == 1 else 0), name, number, text))

    chosen: list[dict[str, Any]] = []
    per_file: dict[str, int] = {}
    for _, name, number, text in sorted(scored, key=lambda s: (-s[0], s[1], s[2])):
        if per_file.get(name, 0) < 2:
            per_file[name] = per_file.get(name, 0) + 1
            chosen.append({"file": name, "page": number, "text": text[:3000]})
        if len(chosen) >= limit:
            break
    return chosen
