"""Change part of a draft on request, leaving every other paragraph untouched.

Code works out which paragraphs are meant and splices the result back; the
model only rewrites those, and what it writes is checked like a first draft.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from app.ai.evidence.compose import check_warnings, compose_draft
from app.ai.evidence.ledger import render, select_for_prompt
from app.ai.evidence.verify import Verification, verify

_ID = re.compile(r"\[([FCPD]\d+)\]")
_HEADING = re.compile(r"^(?:#{1,4}\s+(.+)|\*\*([^*]{1,80})\*\*:?)$")
_ORDINALS = ("first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth")
_PARAGRAPH_NUMBER = re.compile(
    rf"\b(?:({'|'.join(_ORDINALS)}|last|\d+(?:st|nd|rd|th))\s+paragraph|paragraph\s+(\d+))\b",
    re.IGNORECASE,
)
_ABOUT = re.compile(
    r"\b(?:paragraph|sentence|part|text|statement)s?\s+(?:about|on|mentioning|that mentions)\s+"
    r"(?:the\s+)?(.+?)[.!?]?$",
    re.IGNORECASE,
)
_REMOVE = re.compile(r"^\s*(?:please\s+)?(remove|delete|drop|cut)\b", re.IGNORECASE)
_ADD = re.compile(r"^\s*(?:please\s+)?(add|insert|append|include|find)\b", re.IGNORECASE)
_SEARCH = re.compile(
    r"\b(find|search|look up)\b.*\b(papers?|studies|literature|references?|related work)\b",
    re.IGNORECASE,
)
_WHOLE = re.compile(
    r"\b(whole|entire|everything|all (?:of )?(?:it|the (?:draft|paper|text))|the draft|the paper)\b",
    re.IGNORECASE,
)


class RevisionError(ValueError):
    """The change could not be made; the message says what to do instead."""


@dataclass
class Revision:
    body: str
    before: str
    after: str
    checked: Verification | None


def wants_new_papers(instruction: str) -> bool:
    return bool(_SEARCH.search(instruction))


def split_blocks(body: str) -> list[str]:
    return [b.strip() for b in re.split(r"\n\s*\n", body) if b.strip()]


def _heading(block: str) -> str:
    match = _HEADING.match(block.splitlines()[0].strip())
    return (match[1] or match[2]).strip("* :").lower() if match else ""


def _is_prose(block: str) -> bool:
    return not (_heading(block) and len(block.splitlines()) == 1)


def find_targets(instruction: str, blocks: list[str]) -> list[int]:
    """Indexes of the blocks the instruction refers to, or [] if it is unclear."""
    prose = [i for i, block in enumerate(blocks) if _is_prose(block)]

    if match := _PARAGRAPH_NUMBER.search(instruction):
        word = (match[1] or match[2]).lower()
        if word == "last":
            position = len(prose) - 1
        elif word in _ORDINALS:
            position = _ORDINALS.index(word)
        else:
            position = int(re.sub(r"\D", "", word)) - 1
        return [prose[position]] if 0 <= position < len(prose) else []

    if about := _ABOUT.search(instruction):
        terms = [w for w in re.findall(r"\w+", about[1].lower()) if len(w) > 2]
        found = [i for i in prose if terms and all(t in blocks[i].lower() for t in terms)]
        if found:
            return found

    lowered = instruction.lower()
    for start, block in enumerate(blocks):
        name = _heading(block)
        if name and re.search(rf"\b{re.escape(name)}\b", lowered):
            section = [start]
            while section[-1] + 1 < len(blocks) and not _heading(blocks[section[-1] + 1]):
                section.append(section[-1] + 1)
            return section

    if re.search(r"\bconclusion\b", lowered):
        return [i for i in prose if blocks[i].lower().startswith(("in conclusion", "to conclude"))]
    if re.search(r"\bintroduction\b", lowered):
        return prose[:1]
    if _WHOLE.search(instruction):
        return list(range(len(blocks)))
    return []


async def _choose_target(llm: Any, instruction: str, blocks: list[str]) -> list[int]:
    listing = "\n".join(f"{i + 1}. {block[:160]}" for i, block in enumerate(blocks))
    reply = await llm.generate_text(
        prompt=(
            f"Paragraphs:\n{listing}\n\nRequest: {instruction}\n"
            "Which one paragraph does the request change? Reply with its number only."
        ),
        system_prompt="You reply with a single number.",
    )
    match = re.search(r"\d+", str(reply))
    index = int(match[0]) - 1 if match else -1
    return [index] if 0 <= index < len(blocks) else []


def evidence_for_edit(
    body: str, ledger: list[dict[str, str]], new_ids: list[str]
) -> list[dict[str, str]]:
    """What the model is shown: new papers and what the draft already cites first."""
    wanted = new_ids + _ID.findall(body)
    first = [e for i in dict.fromkeys(wanted) for e in ledger if e["id"] == i]
    shown = select_for_prompt(first)
    used = sum(len(e["text"]) for e in shown)
    rest = [e for e in ledger if e["id"] not in wanted]
    return shown + select_for_prompt(rest, budget=max(0, 6000 - used))


def _strip_wrapping(reply: str) -> str:
    text = reply.strip()
    text = re.sub(r"^```\w*\n|\n```$", "", text)
    # small models like to announce what follows
    return re.sub(r"^(?:here(?: is|'s)|sure|certainly)[^\n]*:\s*\n+", "", text, flags=re.IGNORECASE)


async def revise(
    llm: Any,
    body: str,
    instruction: str,
    ledger: list[dict[str, str]],
) -> Revision:
    instruction = instruction.strip()
    blocks = split_blocks(body)
    if not instruction or not blocks:
        raise RevisionError("Say what to change in the draft.")

    adding = bool(_ADD.search(instruction))
    removing = bool(_REMOVE.search(instruction))
    targets = [] if adding else find_targets(instruction, blocks)
    if not adding and not targets and not removing:
        targets = await _choose_target(llm, instruction, blocks)
    if not adding and not targets:
        raise RevisionError(
            "I could not tell which part you mean. Name the section or say, "
            "for example, 'second paragraph'."
        )

    if removing:
        kept = [b for i, b in enumerate(blocks) if i not in targets]
        before = "\n\n".join(blocks[i] for i in targets)
        return Revision("\n\n".join(kept), before, "", None)

    old = "\n\n".join(blocks[i] for i in targets)
    task = (
        "Write only the new text to add to the draft (a heading if it is a new "
        "section, then its paragraphs). Do not repeat the existing draft."
        if adding
        else "Rewrite only the text below as requested. Reply with the rewritten "
        f"text and nothing else.\n\nText:\n{old}"
    )
    evidence = render(ledger) or "(none)"
    prompt = (
        f"Request: {instruction}\n\n{task}\n\n"
        + (f"Existing draft, for context:\n{body[:2500]}\n\n" if adding else "")
        + f"Evidence (the only facts you may report):\n{evidence}\n\n"
        "Rules: cite evidence IDs in square brackets. Never write a number that is "
        "not in the evidence or the request. Say what a paper found only if its "
        "text says so, reusing its key words. Do not write a reference list."
    )
    reply = await llm.generate_text(
        prompt=prompt,
        system_prompt="You are a careful academic editor. Output only the requested text.",
    )
    # figures the user typed, or that were already accepted, are not new inventions
    checked = verify(_strip_wrapping(str(reply)), ledger, f"{instruction}\n{old}")
    new_blocks = split_blocks(checked.text)
    if not any(_is_prose(b) for b in new_blocks):
        reasons = "; ".join(check_warnings(checked)) or "The model returned no text."
        raise RevisionError(f"Nothing could be changed. {reasons}")

    if adding:
        # new material goes before the conclusion, if there is one
        position = next(
            (
                i
                for i, b in enumerate(blocks)
                if _heading(b) == "conclusion"
                or b.lower().startswith(("in conclusion", "to conclude"))
            ),
            len(blocks),
        )
        result = blocks[:position] + new_blocks + blocks[position:]
    else:
        result = blocks[: targets[0]] + new_blocks
        result += [b for i, b in enumerate(blocks) if i > targets[0] and i not in targets]
    return Revision(
        "\n\n".join(result), "" if adding else old, "\n\n".join(new_blocks), checked
    )


def revised_draft(
    previous: dict[str, Any],
    revision: Revision,
    ledger: list[dict[str, str]],
    instruction: str,
) -> dict[str, Any]:
    """The result record for the changed draft, in the writer's format."""
    body = revision.body
    cited = list(dict.fromkeys(_ID.findall(body)))
    # keep what the earlier draft cited even if it was not shown to the model now
    entries = {e["id"]: e for e in previous.get("references") or []}
    entries.update({e["id"]: e for e in ledger})
    cited = [i for i in cited if i in entries]

    old_support = (previous.get("verification") or {}).get("support") or []
    new_support = revision.checked.support if revision.checked else []
    support = [s for s in old_support + new_support if s["claim"] in body]
    warnings = check_warnings(revision.checked) if revision.checked else []

    return {
        **previous,
        "written_text": compose_draft(
            body, cited, list(entries.values()), support, warnings
        ),
        "body": body,
        "references": [
            {k: v for k, v in entries[i].items() if k != "text"} for i in cited
        ],
        "instruction": instruction,
        "verification": {"cited": cited, "support": support},
    }
