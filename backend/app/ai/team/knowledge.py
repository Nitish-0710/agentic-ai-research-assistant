"""Paper Analysis, Literature Review and Research Gap agents."""

from __future__ import annotations

import re
from typing import Any

from app.ai.agents.contracts import AgentRequest, AgentResponse
from app.ai.evidence.claims import abstract_of, supporting_passage
from app.ai.evidence.verify import verify
from app.ai.team import common

MAX_PAPERS = 8
_FIELDS = ("Method", "Finding", "Limitation")


def _short(entry: dict[str, Any]) -> str:
    paper = entry.get("paper") or {}
    authors = paper.get("authors") or []
    if authors:
        name = str(authors[0]).split()[-1] + (" et al." if len(authors) > 1 else "")
        return f"{name} ({paper['year']})" if paper.get("year") else name
    return str(entry["label"])


async def analyse_papers(agent: Any, request: AgentRequest) -> AgentResponse:
    """One structured note per source, each line traceable to its text."""
    sources = [e for e in common.sources_in(common.ledger_of(request)) if abstract_of(e)]
    if not sources:
        return common.failed(agent, request, "No papers with readable text to analyse.")

    notes: list[dict[str, str]] = []
    for entry in sources[:MAX_PAPERS]:
        reply = await common.ask(
            agent.llm_service,
            "From the text below only, copy the key wording into three lines:\n"
            "Method: <one sentence on what was done>\n"
            "Finding: <one sentence on what was found>\n"
            "Limitation: <one sentence, or 'not stated'>\n\n"
            f"{entry['label']}\n{abstract_of(entry)[:1800]}",
        )
        note = {"id": entry["id"], "title": _short(entry)}
        for field in _FIELDS:
            match = re.search(rf"^\W*{field}\W*:\s*(.+)$", reply, re.IGNORECASE | re.MULTILINE)
            value = match[1].strip(" *") if match else ""
            # kept only if the paper's own text says it
            if value and not value.lower().startswith("not stated"):
                passage = supporting_passage(f"{value} [{entry['id']}]", entry)
                if passage is not None:
                    note[field.lower()] = value
        notes.append(note)

    lines = []
    for note in notes:
        lines.append(f"### [{note['id']}] {note['title']}")
        lines += [f"- {f}: {note.get(f.lower(), 'not stated in the abstract')}" for f in _FIELDS]
    return common.done(agent, request, {"analysis": "\n".join(lines), "paper_notes": notes})


def _quoted(note: dict[str, str], entry: dict[str, Any]) -> tuple[str, str]:
    """A quotation taken from the paper itself, never from the model's wording of it."""
    text = note.get("finding") or note.get("method")
    passage = supporting_passage(f"{text} [{entry['id']}]", entry) if text else None
    if not passage:
        return "", ""
    quote = re.split(r"(?<=[.!?])\s+(?=[A-Z])", passage)[0].strip().rstrip(".")
    return f'{note['title']} write: "{quote}" [{entry['id']}].', passage


async def _sentence_about(
    agent: Any, note: dict[str, str], entry: dict[str, Any]
) -> tuple[str, str]:
    """One sentence on one paper, and the passage of its text that backs it."""
    reply = await common.ask(
        agent.llm_service,
        f"Write ONE sentence for a related-work section saying what {note['title']} did "
        f"or found. Start with '{note['title']}', reuse the key words of the text, add "
        f"no numbers or opinions, and end with [{entry['id']}].\n\n{abstract_of(entry)[:1500]}",
    )
    sentence = " ".join(reply.split()).strip('"')
    if f"[{entry['id']}]" in sentence and sentence.count("[") == 1:
        passage = supporting_passage(sentence, entry)
        if passage:
            return sentence, passage
    return _quoted(note, entry)


async def review_literature(agent: Any, request: AgentRequest) -> AgentResponse:
    """One checked sentence per paper, so nothing in it is unattributed."""
    notes = (common.artifacts(request).get("paper_analysis_agent") or {}).get("paper_notes") or []
    entries = {e["id"]: e for e in common.sources_in(common.ledger_of(request))}
    if not entries:
        return common.failed(agent, request, "No literature was found to review.")

    sentences: list[str] = []
    support: list[dict[str, str]] = []
    for note in notes:
        entry = entries.get(note["id"])
        if entry is None:
            continue
        sentence, passage = await _sentence_about(agent, note, entry)
        if sentence:
            sentences.append(sentence)
            support.append({"id": entry["id"], "claim": sentence, "passage": passage})
    if not sentences:
        return common.failed(agent, request, "No supported statement could be written.")
    text = "\n\n".join(
        " ".join(sentences[i : i + 3]) for i in range(0, len(sentences), 3)
    )
    return common.done(
        agent,
        request,
        {"review": text, "support": support, "sources_used": [s["id"] for s in support]},
    )


async def find_gaps(agent: Any, request: AgentRequest) -> AgentResponse:
    done = common.artifacts(request)
    analysis = done.get("paper_analysis_agent") or {}
    notes = analysis.get("analysis", "")
    review = (done.get("literature_review_agent") or {}).get("review", "")
    ledger = common.ledger_of(request)
    if not notes and not review:
        return common.failed(agent, request, "No analysed literature to find gaps in.")

    project = common.of_kind(ledger, "FC")
    project_text, project_shown = common.evidence_block(project, budget=2000)
    shown = common.sources_in(ledger) + project_shown
    known = {e["id"] for e in shown}
    reply = await common.ask_json(
        agent.llm_service,
        f"Topic: {common.topic_of(request)}\n\nPaper notes:\n{notes[:3500]}\n\n"
        + (f"This project:\n{project_text}\n\n" if project else "")
        + "Name 3 research gaps these sources leave open. These are your interpretation: "
        "one cautious sentence each, no numbers. Reply as JSON: "
        '{"gaps": [{"gap": "...", "sources": ["P1"]}]}',
    )
    bullets: list[str] = []
    for item in reply.get("gaps") or []:
        if not isinstance(item, dict):
            continue
        cited = [str(i).strip("[] ") for i in item.get("sources") or []]
        # a gap hung on every paper says nothing about where it came from
        cited = [i for i in dict.fromkeys(cited) if i in known][:2]
        gap = " ".join(str(item.get("gap", "")).split()).rstrip(".")
        if not gap or not cited:
            continue
        marks = "".join(f"[{i}]" for i in cited)
        checked = verify(f"{gap} {marks}.", shown, common.topic_of(request), check_claims=False)
        if checked.text:
            bullets.append(f"- {checked.text}")
    if not bullets:
        # what the papers themselves name as limits is still a sound starting point
        bullets = [
            f"- {n['title']} note a limitation: {n['limitation'].rstrip('.')} [{n['id']}]."
            for n in analysis.get("paper_notes") or []
            if n.get("limitation")
        ][:3]
    if not bullets:
        return common.failed(agent, request, "No research gap could be stated.")
    gaps = "\n".join(bullets[:3])
    return common.done(
        agent,
        request,
        {
            "gap_analysis": "Interpretation drawn from the retrieved abstracts, "
            f"not a finding of any paper:\n\n{gaps}",
            "gaps": gaps,
        },
    )
