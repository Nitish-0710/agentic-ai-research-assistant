"""Write a run's draft into the workspace."""

from __future__ import annotations

import hashlib
import re
from typing import Any

from app.ai.export import charts
from app.ai.export.latex import to_bibtex, to_latex
from app.ai.export.manuscript import (
    Block,
    Manuscript,
    build_manuscript,
    title_from_goal,
)
from app.ai.export.word import to_docx
from app.platform.workspace.file_access import ControlledFileAccess

# not indexed or searched, so exported drafts never become their own evidence
EXPORT_DIR = "paper-exports"


class NoDraftError(ValueError):
    """The run has not produced a draft to export."""


def latest_draft(agent_results: list[Any]) -> dict[str, Any]:
    for response in reversed(agent_results or []):
        get = response.get if isinstance(response, dict) else lambda k: getattr(response, k, None)
        data = get("result")
        if get("agent_id") == "writing_agent" and isinstance(data, dict):
            if str(data.get("written_text") or "").strip():
                return data
    raise NoDraftError("This chat has no written draft to export yet.")


def _add_chart(manuscript: Manuscript, rows: list[dict[str, Any]]) -> None:
    """A bar chart of the measured values, placed after their table."""
    chosen = charts.chartable(rows)
    tables = [
        i
        for i, block in enumerate(manuscript.blocks)
        if block.kind == "table" and block.rows[0][:2] == ["Measure", "Value"]
    ]
    if chosen and tables:
        manuscript.images["figure1.png"] = charts.bar_chart(chosen)
        caption = "Measured values from the command output."
        manuscript.blocks.insert(
            tables[0] + 1, Block("figure", caption, rows=[["figure1.png"]])
        )


def save_draft(
    goal: str,
    agent_results: list[Any],
    files: ControlledFileAccess,
    saved: dict[str, str] | None = None,
) -> dict[str, str]:
    """Write the draft as one Markdown file the owner can open and edit.

    ``saved`` records what was last written. The same file is updated only while
    the owner has not changed it; otherwise their copy is left alone.
    """
    draft = latest_draft(agent_results)
    text = str(draft["written_text"]).rstrip() + "\n"
    digest = hashlib.sha256(text.encode()).hexdigest()

    path = (saved or {}).get("path")
    if path and files.exists(path):
        current = files.read_text(path).replace("\r\n", "\n")
        if hashlib.sha256(current.encode()).hexdigest() == (saved or {}).get("digest"):
            files.write_text(path, text)
            return {"path": path, "digest": digest}
        if current == text:
            return {"path": path, "digest": digest}

    title = str(draft.get("title") or title_from_goal(goal))
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower())[:40].strip("-") or "paper"
    path, number = f"{EXPORT_DIR}/drafts/{slug}.md", 1
    while files.exists(path):
        number += 1
        path = f"{EXPORT_DIR}/drafts/{slug}-{number}.md"
    files.write_text(path, text)
    return {"path": path, "digest": digest}


def export_draft(
    goal: str, agent_results: list[Any], files: ControlledFileAccess
) -> list[str]:
    """Create .tex, .bib and .docx in a new folder and return their paths.

    Earlier exports are never overwritten: the researcher may have edited them.
    """
    draft = latest_draft(agent_results)
    manuscript = build_manuscript(
        goal,
        str(draft.get("body") or draft["written_text"]),
        list(draft.get("references") or []),
    )
    manuscript.title = str(draft.get("title") or manuscript.title)
    _add_chart(manuscript, draft.get("measurements") or [])

    slug = re.sub(r"[^a-z0-9]+", "-", manuscript.title.lower())[:40].strip("-") or "paper"
    folder, number = f"{EXPORT_DIR}/{slug}", 1
    while files.resolve_path(folder).exists():
        number += 1
        folder = f"{EXPORT_DIR}/{slug}-{number}"

    written = [f"{folder}/paper.tex", f"{folder}/paper.docx"]
    files.write_text(written[0], to_latex(manuscript))
    files.write_bytes(written[1], to_docx(manuscript))
    for name, data in manuscript.images.items():
        files.write_bytes(f"{folder}/{name}", data)
        written.append(f"{folder}/{name}")
    if manuscript.references:
        written.insert(1, f"{folder}/references.bib")
        files.write_text(written[1], to_bibtex(manuscript))
    return written
