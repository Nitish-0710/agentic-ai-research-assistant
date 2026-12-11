"""A format-neutral view of a draft: blocks of text and numbered references.

Papers and workspace documents become numbered references in order of first
use. File and command evidence is provenance, not literature, so its markers
leave the text; the .tex keeps them as comments.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

_MARKERS = re.compile(r"[ \t]*((?:\[[FCPD]\d+\])+)")
_ID = re.compile(r"[FCPD]\d+")
_HEADING = re.compile(r"^(#{1,4})\s+(.*)$")
_BOLD_HEADING = re.compile(r"^\*\*([^*]{1,80})\*\*:?$")
_BULLET = re.compile(r"^\s*[-*•]\s+(.*)$")
_NUMBERED = re.compile(r"^\s*\d+[.)]\s+(.*)$")
_TABLE_RULE = re.compile(r"^\|?[\s:\-|]+\|?$")
_APPENDICES = re.compile(r"\n+(?:## References|## Abstract passages|> \*\*Check before use)")
_NUMBERING = re.compile(r"^\d+(?:\.\d+)*[.)]?\s+")


@dataclass
class Block:
    kind: str  # heading, paragraph, bullet, numbered, code, table, figure
    text: str = ""
    level: int = 1
    rows: list[list[str]] = field(default_factory=list)
    provenance: list[str] = field(default_factory=list)


@dataclass
class Reference:
    number: int
    evidence_id: str
    label: str
    paper: dict[str, Any]


@dataclass
class Manuscript:
    title: str
    blocks: list[Block]
    references: list[Reference]
    images: dict[str, bytes] = field(default_factory=dict)


def title_from_goal(goal: str) -> str:
    topic = re.sub(
        r"^.*?\b(?:paper|manuscript|survey|article|report|section|literature)\b"
        r"(?:\s+for a paper)?\s*(?:about|on|for|regarding|:)\s*",
        "",
        goal.strip(),
        flags=re.IGNORECASE | re.DOTALL,
    )
    topic = re.sub(r"^(?:my|our|this) project\s*:\s*", "", topic, flags=re.IGNORECASE)
    topic = re.split(r"(?<=[a-z0-9\)])[.!?](?:\s|$)", topic)[0].strip(" .:\n")
    topic = re.sub(r"^(?:a|an|the)\s+", "", topic, flags=re.IGNORECASE)
    words = topic.split()[:16]
    title = " ".join(words) or "Untitled Paper"
    return title[0].upper() + title[1:]


def build_manuscript(
    goal: str, body: str, references: list[dict[str, Any]]
) -> Manuscript:
    """``references`` are the ledger entries the draft may cite."""
    body = _APPENDICES.split(body, maxsplit=1)[0]
    known = {entry["id"]: entry for entry in references}
    numbered: dict[str, Reference] = {}

    def number(match: re.Match[str], provenance: list[str]) -> str:
        marks = []
        for evidence_id in _ID.findall(match.group(1)):
            entry = known.get(evidence_id)
            if evidence_id[0] in "FC":
                label = entry["label"] if entry else evidence_id
                provenance.append(f"{evidence_id}: {label}")
                continue
            if entry is None:
                continue
            ref = numbered.setdefault(
                evidence_id,
                Reference(
                    len(numbered) + 1,
                    evidence_id,
                    entry["label"],
                    entry.get("paper") or {"title": entry["label"]},
                ),
            )
            marks.append(f"[{ref.number}]")
        return f" {''.join(marks)}" if marks else ""

    blocks: list[Block] = []

    def add(kind: str, text: str, level: int = 1) -> None:
        provenance: list[str] = []
        text = _MARKERS.sub(lambda m: number(m, provenance), text).strip()
        if text:
            blocks.append(Block(kind, text, level, provenance=provenance))

    paragraph: list[str] = []

    def flush() -> None:
        if paragraph:
            add("paragraph", " ".join(paragraph))
            paragraph.clear()

    lines = body.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index].rstrip()
        index += 1
        if line.lstrip().startswith("```"):
            flush()
            code = []
            while index < len(lines) and not lines[index].lstrip().startswith("```"):
                code.append(lines[index])
                index += 1
            index += 1
            blocks.append(Block("code", "\n".join(code)))
        elif line.lstrip().startswith("|"):
            flush()
            rows = [line]
            while index < len(lines) and lines[index].lstrip().startswith("|"):
                rows.append(lines[index].rstrip())
                index += 1
            cells = [
                [_MARKERS.sub(lambda m: number(m, []), c).strip() for c in r.strip().strip("|").split("|")]
                for r in rows
                if not _TABLE_RULE.match(r.strip())
            ]
            if cells:
                blocks.append(Block("table", rows=cells))
        elif heading := _HEADING.match(line):
            flush()
            add("heading", _NUMBERING.sub("", heading[2].strip("* ")), max(1, len(heading[1]) - 1))
        elif bold := _BOLD_HEADING.match(line.strip()):
            flush()
            add("heading", _NUMBERING.sub("", bold[1].strip(": ")))
        elif bullet := _BULLET.match(line):
            flush()
            add("bullet", bullet[1])
        elif item := _NUMBERED.match(line):
            flush()
            add("numbered", item[1])
        elif not line.strip():
            flush()
        else:
            paragraph.append(line.strip())
    flush()

    return Manuscript(title_from_goal(goal), blocks, list(numbered.values()))
