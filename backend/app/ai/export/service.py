"""Write a run's draft into the workspace."""

from __future__ import annotations

import re
from typing import Any

from app.ai.export.latex import to_bibtex, to_latex
from app.ai.export.manuscript import build_manuscript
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

    slug = re.sub(r"[^a-z0-9]+", "-", manuscript.title.lower()).strip("-")[:40] or "paper"
    folder, number = f"{EXPORT_DIR}/{slug}", 1
    while files.resolve_path(folder).exists():
        number += 1
        folder = f"{EXPORT_DIR}/{slug}-{number}"

    written = [f"{folder}/paper.tex", f"{folder}/paper.docx"]
    files.write_text(written[0], to_latex(manuscript))
    files.write_bytes(written[1], to_docx(manuscript))
    if manuscript.references:
        written.insert(1, f"{folder}/references.bib")
        files.write_text(written[1], to_bibtex(manuscript))
    return written
