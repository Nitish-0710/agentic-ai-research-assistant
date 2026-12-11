"""Evidence ledger: everything a draft may cite, each item with a short ID.

F = workspace file, C = command output, P = paper from an academic index,
D = passage from an indexed workspace document.

The ledger is derived from recorded agent results, never from model prose.
Results are only ever appended, so IDs stay the same across one run.
"""

from __future__ import annotations

from typing import Any

from app.ai.evidence.claims import NO_ABSTRACT
from app.ai.evidence.secrets import is_secret_file, redact

PROMPT_BUDGET = 6000
_ITEM_LIMITS = {"C": 1500, "F": 1400, "P": 900, "D": 700}
_PRIORITY = "CFPD"


def _get(item: Any, key: str) -> Any:
    return item.get(key) if isinstance(item, dict) else getattr(item, key, None)


def _paper_label(paper: dict[str, Any]) -> str:
    authors = paper.get("authors") or []
    if isinstance(authors, str):
        authors = [authors]
    parts = [", ".join(str(a) for a in authors[:6]), f'"{paper.get("title")}"']
    parts += [str(paper[k]) for k in ("venue", "year") if paper.get(k)]
    if paper.get("doi"):
        parts.append(f"doi:{paper['doi']}")
    elif paper.get("url"):
        parts.append(str(paper["url"]))
    return " ".join(", ".join(p for p in parts if p).split())


def build_ledger(
    results: list[Any] | None, documents: list[Any] | None = None
) -> list[dict[str, str]]:
    """Return evidence entries ``{id, label, text}`` in a stable order."""
    entries: list[dict[str, str]] = []
    counts = dict.fromkeys(_PRIORITY, 0)
    seen: set[tuple[str, str]] = set()

    def add(kind: str, key: str, label: str, text: str, **extra: Any) -> None:
        if (kind, key) in seen or not text.strip():
            return
        seen.add((kind, key))
        counts[kind] += 1
        entries.append(
            {
                "id": f"{kind}{counts[kind]}",
                "label": label,
                "text": redact(text),
                **extra,
            }
        )

    for response in results or []:
        data = _get(response, "result")
        if not isinstance(data, dict):
            continue

        for excerpt in data.get("file_excerpts") or []:
            path = str(excerpt.get("path", ""))
            if path and not is_secret_file(path):
                add("F", path, path, str(excerpt.get("content", "")))

        if _get(response, "agent_id") == "workspace_execution_tool":
            command = str(data.get("command", ""))
            output = f"{data.get('stdout', '')}\n{data.get('stderr', '')}".strip()
            code = data.get("exit_code")
            add(
                "C",
                f"{command}\n{output}",
                f"output of `{command}` (exit code {code})",
                f"exit code {code}\n{output}",
            )

        # papers whose abstract we have come first: only those say what was found
        papers = sorted(
            data.get("papers") or [],
            key=lambda p: not (isinstance(p, dict) and p.get("abstract")),
        )
        for paper in papers:
            if not isinstance(paper, dict) or not paper.get("title"):
                continue
            label = _paper_label(paper)
            abstract = str(paper.get("abstract") or "")
            key = str(paper.get("doi") or paper.get("title")).lower()
            metadata = {
                k: paper.get(k)
                for k in ("title", "authors", "year", "venue", "doi", "url")
            }
            add("P", key, label, f"{label}\n{abstract or NO_ABSTRACT}", paper=metadata)

    # pages of the owner's own PDFs, read by the literature search agent
    for response in results or []:
        data = _get(response, "result")
        for page in (data.get("library") if isinstance(data, dict) else None) or []:
            label = f"{page['file']}, p. {page['page']}"
            add("D", label, label, str(page["text"]), page=page["page"])

    for document in documents or []:
        text = _get(document, "content") or _get(document, "text")
        if not isinstance(text, str):
            continue
        metadata = _get(document, "metadata") or {}
        name = str(
            _get(document, "file_name")
            or _get(document, "relative_path")
            or metadata.get("relative_path")
            or metadata.get("file_name")
            or ""
        )
        if name and not is_secret_file(name):
            add("D", text, name, text)

    return entries


def select_for_prompt(
    ledger: list[dict[str, str]], budget: int = PROMPT_BUDGET
) -> list[dict[str, str]]:
    """Trim the ledger to what fits a small model's context window.

    Only what the model was actually shown can be cited, so callers verify
    against this selection.
    """
    shown: list[dict[str, str]] = []
    used = 0
    for entry in sorted(ledger, key=lambda e: _PRIORITY.index(e["id"][0])):
        kind = entry["id"][0]
        text = entry["text"]
        limit = _ITEM_LIMITS[kind]
        if len(text) > limit:
            # the end of command output holds the results; elsewhere, the start
            text = text[-limit:] if kind == "C" else text[:limit]
        if used + len(text) > budget:
            continue
        used += len(text)
        shown.append({**entry, "text": text})
    return shown


def render(ledger: list[dict[str, str]]) -> str:
    return "\n\n".join(f"[{e['id']}] {e['label']}\n{e['text']}" for e in ledger)
