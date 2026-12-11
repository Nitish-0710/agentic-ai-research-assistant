"""Does a paper's abstract actually say what a sentence claims it says?

A word-overlap test, deliberately strict: a loose paraphrase is rejected
rather than letting a real reference carry a claim it never made. It matches
wording, not meaning, so the matching passage is shown to the reader.
"""

from __future__ import annotations

import re
import unicodedata

NO_ABSTRACT = (
    "(No abstract available. You may name it as related work but must not "
    "describe its methods or findings.)"
)
_MIN_COVERAGE = 0.7

_WORD = re.compile(r"[a-z][a-z\-]{2,}|\d+(?:\.\d+)?")
_CITATION = re.compile(r"\[[FCPD]\d+\]")
_ABSTRACT_BREAK = re.compile(r"(?<=[.!?])\s+(?=[A-Z])")

# words that name a paper or join clauses, without asserting anything about it
_FILLER = frozenset(
    """
    the and for with that this these those from their its his her our was were are
    has have had been being also which who whom while when where into onto over
    about such using use used uses based than then them they there here however
    similarly furthermore moreover additionally example instance including include
    includes study studies paper papers work works research article author authors
    related literature other another several recent previous prior existing
    approach approaches method methods titled entitled called named presented
    presents present proposed proposes propose describes described discusses
    discussed addresses addressed explores explored investigates investigated
    find finds found report reports reported show shows showed shown
    demonstrate demonstrates demonstrated achieve achieves achieved
    examines examined considers considered topic subject problem
    """.split()
)
_NEGATIONS = frozenset("not no never cannot neither nor without fails failed".split())
_COMPARISON = re.compile(
    r"\b(consistent with|similar to|similar results|in line with|agrees? with|"
    r"comparable (?:to|with)|in contrast|compared (?:to|with)|outperform\w*|"
    r"confirms?|corroborat\w+|aligns? with)\b",
    re.IGNORECASE,
)
_PRIOR_WORK = re.compile(
    r"\b((?:previous|prior|other|existing|earlier|several|many|recent) "
    r"(?:studies|study|work|works|research|literature|researchers|authors|findings)|the literature|"
    r"researchers have|it has been shown|studies have)\b",
    re.IGNORECASE,
)


def _stem(word: str) -> str:
    for suffix in ("ation", "ing", "ied", "ies", "ed", "es", "ly", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            word = word[: -len(suffix)]
            break
    return word[:7]


def _words(text: str) -> set[str]:
    # so that "Naïve" and "naive" are the same word
    plain = unicodedata.normalize("NFKD", text.lower())
    plain = "".join(c for c in plain if not unicodedata.combining(c))
    return {_stem(w) for w in _WORD.findall(plain)}


def mentions_prior_work(sentence: str) -> bool:
    """A statement about "previous studies" needs to say which."""
    return bool(_PRIOR_WORK.search(sentence))


def abstract_of(entry: dict[str, str]) -> str:
    text = entry["text"]
    body = text[len(entry["label"]) :] if text.startswith(entry["label"]) else text
    body = body.strip()
    return "" if body == NO_ABSTRACT else body


def supporting_passage(sentence: str, entry: dict[str, str]) -> str | None:
    """Return the abstract passage behind ``sentence``, or None if there is none.

    An empty string means the sentence only names the paper, which needs none.
    """
    claim = _CITATION.sub("", sentence)
    if _COMPARISON.search(claim):
        return None  # an abstract cannot show how our results relate to theirs

    naming = _words(entry["label"]) | {_stem(w) for w in _FILLER}
    asserted = _words(claim) - naming
    if not asserted:
        return ""

    parts = [p.strip() for p in _ABSTRACT_BREAK.split(abstract_of(entry)) if p.strip()]
    # a claim may draw on up to three neighbouring sentences
    windows = [
        " ".join(parts[start : start + size])
        for size in (1, 2, 3)
        for start in range(len(parts) - size + 1)
    ]
    negated = bool(_NEGATIONS & set(re.findall(r"[a-z]+", claim.lower())))

    best, best_score = None, 0.0
    for window in windows:
        found = _words(window)
        score = len(asserted & found) / len(asserted)
        if score < _MIN_COVERAGE or score <= best_score:
            continue
        if negated != bool(_NEGATIONS & set(re.findall(r"[a-z]+", window.lower()))):
            continue
        numbers = {w for w in asserted if w[0].isdigit()}
        if numbers - found:
            continue
        best, best_score = window, score
    return best
