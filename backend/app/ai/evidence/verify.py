"""Check a draft against the evidence ledger without asking a model.

This checks that citations exist and that quoted figures appear in recorded
evidence. It cannot check that a sentence means what its source says.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.ai.evidence.claims import mentions_prior_work, supporting_passage

_ID_GROUP = re.compile(r"\[\s*([FCPD]\d+(?:\s*[,;]\s*[FCPD]\d+)*)\s*\]")
_ID = re.compile(r"[FCPD]\d+")
_NUMBERED_CITATION = re.compile(r"[ \t]*\[\d+(?:\s*[,\-–]\s*\d+)*\]")
_AUTHOR_YEAR = re.compile(
    r"[ \t]*\((?:[A-Z][\w'’\-]+)(?: et al\.?| (?:and|&) [A-Z][\w'’\-]+)?,? "
    r"(?:19|20)\d\d[a-z]?\)"
)
_MODEL_REFERENCES = re.compile(
    r"^\s*(?:#+\s*|\*\*)?(?:references|bibliography)(?:\*\*)?\s*:?\s*$",
    re.IGNORECASE | re.MULTILINE,
)
_SENTENCE_BREAK = re.compile(
    r"(?<=[.!?\]])(?<!\b[A-Z]\.)(?<!\bal\.)\s+(?=[A-Z])"
)
# percentages, decimals, and integers of three digits or more
_FIGURE = re.compile(
    r"(?<![\w.\-])(?:\d{1,3}(?:,\d{3})+(?:\.\d+)?%?|\d+\.\d+%?|\d+%|\d{3,}"
    # a small whole number is a measurement when a unit follows it
    r"|\d{1,2}(?=\s(?:seconds?|ms|minutes?|hours?|GB|MB)\b))"
    r"(?![\w]|\.\d)"
)
# words that make a figure a measurement, which source code alone cannot show
_RESULT = re.compile(
    r"\b(accurac\w+|precision|recall|f1|auc|score[ds]?|error rate|latency|throughput|"
    r"runtime|achiev\w+|outperform\w*)\b",
    re.IGNORECASE,
)
_NUMBER = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")


@dataclass
class Verification:
    text: str
    cited: list[str] = field(default_factory=list)
    unknown_citations: list[str] = field(default_factory=list)
    removed_sentences: list[str] = field(default_factory=list)
    uncited_figures: list[str] = field(default_factory=list)
    unsupported_claims: list[str] = field(default_factory=list)
    support: list[dict[str, str]] = field(default_factory=list)

    @property
    def clean(self) -> bool:
        return not self.faults

    @property
    def faults(self) -> list[str]:
        return (
            [f"citation {c} does not exist" for c in self.unknown_citations]
            + [f"unsupported figure in: {s}" for s in self.removed_sentences]
            + [
                f"the cited paper's text does not say this: {s}"
                for s in self.unsupported_claims
            ]
        )


def _numbers(text: str) -> list[float]:
    return [float(n.replace(",", "")) for n in _NUMBER.findall(text)]


def _is_supported(figure: str, numbers: list[float]) -> bool:
    bare = figure.rstrip("%").replace(",", "")
    decimals = len(bare.partition(".")[2])
    value = float(bare)
    scales = (1.0, 100.0) if figure.endswith("%") else (1.0,)
    return any(
        abs(round(number * scale, decimals) - value) < 1e-9
        for number in numbers
        for scale in scales
    )


def _is_year(figure: str) -> bool:
    return figure.isdigit() and 1900 <= int(figure) <= 2100


def verify(
    draft: str,
    ledger: list[dict[str, str]],
    given_text: str = "",
    check_claims: bool = True,
) -> Verification:
    """Strip invented citations, figures and claims about papers.

    ``given_text`` is material the user supplied, whose figures are theirs.
    ``check_claims`` is off for text that is openly the author's interpretation.
    """
    result = Verification(text="")
    references = _MODEL_REFERENCES.search(draft)
    if references:
        draft = draft[: references.start()]

    known = {entry["id"]: _numbers(entry["text"]) for entry in ledger}
    entries = {entry["id"]: entry for entry in ledger}
    given = _numbers(given_text)
    everything = given + [n for numbers in known.values() for n in numbers]
    measured = given + [
        n for i, numbers in known.items() if not i.startswith("F") for n in numbers
    ]

    def keep_known(match: re.Match[str]) -> str:
        ids = _ID.findall(match.group(1))
        result.unknown_citations += [i for i in ids if i not in known]
        valid = [i for i in ids if i in known]
        return "".join(f"[{i}]" for i in valid)

    def drop(match: re.Match[str]) -> str:
        if match.group(0).strip() in given_text:
            return match.group(0)
        result.unknown_citations.append(match.group(0).strip())
        return ""

    draft = _NUMBERED_CITATION.sub(drop, draft)
    draft = _AUTHOR_YEAR.sub(drop, draft)
    # take the space before a citation too, in case nothing of it survives
    draft = re.sub(
        rf"([ \t]*){_ID_GROUP.pattern}",
        lambda m: m[1] + kept if (kept := keep_known(_ID_GROUP.search(m[0]))) else "",
        draft,
    )

    lines: list[str] = []
    seen: set[str] = set()
    in_code = False
    for line in draft.splitlines():
        if line.lstrip().startswith("```"):
            in_code = not in_code
        if in_code or line.lstrip().startswith(("#", "```")):
            lines.append(line)
            continue

        kept: list[str] = []
        for sentence in _SENTENCE_BREAK.split(line):
            # a model stuck in a loop repeats whole sentences
            if len(sentence) > 40:
                if sentence.strip().lower() in seen:
                    continue
                seen.add(sentence.strip().lower())
            cited = _ID.findall(" ".join(_ID_GROUP.findall(sentence)))
            prose = _ID_GROUP.sub("", sentence)
            prose = re.sub(r"^\s*(?:[-*]\s*)?\d+(?:\.\d+)*[.)]?\s+", "", prose)
            figures = [f for f in _FIGURE.findall(prose) if not _is_year(f)]
            near = given + [n for i in cited for n in known.get(i, [])]
            pool = measured if _RESULT.search(prose) else everything
            if any(not _is_supported(f, pool) for f in figures):
                result.removed_sentences.append(sentence.strip())
                continue
            papers = [
                i
                for i in cited
                if check_claims and (i.startswith("P") or entries.get(i, {}).get("page"))
            ]
            passages = {i: supporting_passage(sentence, entries[i]) for i in papers}
            unattributed = check_claims and not cited and mentions_prior_work(sentence)
            if unattributed or any(p is None for p in passages.values()):
                result.unsupported_claims.append(sentence.strip())
                continue
            result.support += [
                {"id": i, "claim": sentence.strip(), "passage": passage}
                for i, passage in passages.items()
                if passage
            ]
            result.uncited_figures += [
                f for f in figures if not _is_supported(f, near)
            ]
            kept.append(sentence)
        if kept or not line.strip():
            lines.append(" ".join(kept))

    result.text = "\n".join(lines).strip()
    # list only what survived, in the order it appears
    result.cited = list(dict.fromkeys(_ID.findall(" ".join(_ID_GROUP.findall(result.text)))))
    return result


def reference_list(cited: list[str], ledger: list[dict[str, str]]) -> str:
    """Build the reference list from the ledger, never from model output."""
    labels = {entry["id"]: entry["label"] for entry in ledger}
    order = sorted(cited, key=lambda i: ("PDFC".index(i[0]), int(i[1:])))
    return "\n".join(f"[{i}] {labels[i]}" for i in order)
