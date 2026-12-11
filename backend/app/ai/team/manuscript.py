"""The Academic Writing agent: a whole paper, one section at a time, then fixes."""

from __future__ import annotations

import re
from typing import Any

from app.ai.agents.contracts import AgentRequest, AgentResponse
from app.ai.evidence.compose import check_warnings, compose_draft
from app.ai.evidence.verify import Verification, verify
from app.ai.export import charts
from app.ai.team import common
from app.ai.team.outline import from_text

NO_RESULTS = "No experiment was run for this paper, so no results are reported."
NOT_COVERED = "The recorded evidence does not cover this section."
_ID = re.compile(r"\[([FCPD]\d+)\]")

# which kinds of evidence each section may draw on: file, command, paper, document
_ALLOWED = {
    "introduction": "FPD",
    "methodology": "F",
    "results": "CF",
    "discussion": "CPD",
    "conclusion": "CF",
}
_GUIDE = {
    "introduction": "State the problem, why it matters, and what this paper "
    "contributes. Cite at least one source for the background.",
    "methodology": "Describe how the project works, from the files only.",
    "results": "Report what the command output shows, with its exact figures.",
    "discussion": "Interpret the results and state their limits. Be cautious.",
    "conclusion": "Summarise what was shown and what remains open. No new facts.",
}


def _section_evidence(heading: str, ledger: list[dict[str, Any]]) -> list[dict[str, Any]]:
    kinds = _ALLOWED.get(heading.lower())
    if kinds is None:  # survey sections draw on the literature
        return common.sources_in(ledger)
    chosen = common.of_kind(ledger, kinds)
    return chosen or ledger


async def write_section(
    llm: Any,
    heading: str,
    points: list[str],
    topic: str,
    ledger: list[dict[str, Any]],
    extra: str = "",
) -> Verification:
    evidence, shown = common.evidence_block(_section_evidence(heading, ledger))
    return await common.write_checked(
        llm,
        f"Paper topic: {topic}\nWrite only the '{heading}' section, 1 to 3 paragraphs, "
        "without a heading or reference list.\n"
        f"{_GUIDE.get(heading.lower(), '')}\nPoints to cover:\n"
        + "\n".join(f"- {p}" for p in points)
        + f"\n{extra}\n\nEvidence (the only facts you may report):\n{evidence}\n\n"
        "Cite the evidence ID after each factual sentence, like [F1]. Never write a "
        "number that is not in the evidence. Say what a paper found only in its own "
        "key words. If the evidence does not cover a point, leave the point out.",
        shown,
        topic,
    )


def _assemble(title: str, abstract: str, sections: list[tuple[str, str]]) -> str:
    parts = [f"## Abstract\n\n{abstract}"] if abstract else []
    parts += [f"## {heading}\n\n{text}" for heading, text in sections]
    return "\n\n".join(parts)


def with_measurements(
    sections: list[tuple[str, str]], rows: list[dict[str, Any]]
) -> list[tuple[str, str]]:
    """Put the measured values, as printed, at the end of the Results section."""
    if not rows:
        return sections
    return [
        (heading, f"{text.split(charts.CAPTION)[0].rstrip()}\n\n{charts.table(rows)}")
        if heading.lower() == "results"
        else (heading, text)
        for heading, text in sections
    ]


def _draft_record(
    title: str,
    body: str,
    ledger: list[dict[str, Any]],
    support: list[dict[str, str]],
    warnings: list[str],
) -> dict[str, Any]:
    known = {e["id"]: e for e in ledger}
    cited = [i for i in dict.fromkeys(_ID.findall(body)) if i in known]
    support = [s for s in support if s["claim"] in body]
    return {
        "title": title,
        "written_text": f"# {title}\n\n" + compose_draft(body, cited, ledger, support, warnings),
        "body": body,
        "references": [{k: v for k, v in known[i].items() if k != "text"} for i in cited],
        "verification": {"cited": cited, "support": support},
    }


async def write_paper(agent: Any, request: AgentRequest) -> AgentResponse:
    done = common.artifacts(request)
    ledger = common.ledger_of(request)
    topic = common.topic_of(request)
    outline_text = (done.get("outline_agent") or {}).get("outline")
    if not outline_text:
        return common.failed(agent, request, "There is no outline to write from.")
    outline = from_text(outline_text, topic)
    review = done.get("literature_review_agent") or {}

    sections: list[tuple[str, str]] = []
    support: list[dict[str, str]] = list(review.get("support") or [])
    removed = Verification(text="")
    has_command_output = bool(common.of_kind(ledger, "C"))

    for section in outline["sections"]:
        heading, points = section["heading"], section["points"]
        key = heading.lower()
        if key in ("related work", "themes in the literature") and review.get("review"):
            sections.append((heading, review["review"]))  # already checked
            continue
        if key == "results" and not has_command_output:
            sections.append((heading, NO_RESULTS))
            continue
        extra = ""
        if key in ("discussion", "open challenges"):
            gaps = (done.get("research_gap_agent") or {}).get("gaps", "")
            extra = f"Gaps identified earlier (interpretation):\n{gaps[:800]}"
        checked = await write_section(
            agent.llm_service, heading, points, topic, ledger, extra
        )
        support += checked.support
        for name in ("unknown_citations", "removed_sentences", "unsupported_claims"):
            getattr(removed, name).extend(getattr(checked, name))
        sections.append((heading, checked.text or NOT_COVERED))

    body_so_far = _assemble(outline["title"], "", sections)
    abstract_reply = await common.ask(
        agent.llm_service,
        "Write an abstract of 80 to 120 words for the paper below. Use only what it "
        f"says, with no citations and no new numbers.\n\n{body_so_far[:5000]}",
    )
    abstract = verify(
        _ID.sub("", abstract_reply), ledger, f"{body_so_far}\n{topic}", check_claims=False
    ).text

    rows = charts.measurements(ledger)
    body = _assemble(outline["title"], abstract, with_measurements(sections, rows))
    record = _draft_record(outline["title"], body, ledger, support, check_warnings(removed))
    record["measurements"] = rows
    record["sections"] = [heading for heading, _ in sections]
    return common.done(agent, request, record)


def split_sections(body: str) -> list[tuple[str, str]]:
    parts = re.split(r"^## (.+)$", body, flags=re.MULTILINE)
    return [(parts[i].strip(), parts[i + 1].strip()) for i in range(1, len(parts) - 1, 2)]


async def apply_review(agent: Any, request: AgentRequest) -> AgentResponse:
    """Second writing pass: fix the sections the reviewer agent complained about."""
    done = common.artifacts(request)
    draft = done.get("writing_agent") or {}
    if not draft.get("body"):
        return common.failed(agent, request, "There is no draft to revise.")
    issues = (done.get("reviewer_agent") or {}).get("issues") or []
    ledger = common.ledger_of(request)
    topic = common.topic_of(request)

    wanted: dict[str, list[str]] = {}
    for issue in issues:
        wanted.setdefault(str(issue.get("section", "")).lower(), []).append(issue["problem"])

    sections = split_sections(draft["body"])
    support = list((draft.get("verification") or {}).get("support") or [])
    revised: list[str] = []
    for index, (heading, text) in enumerate(sections):
        problems = wanted.get(heading.lower())
        fixed = text in (NO_RESULTS, NOT_COVERED)
        # related work was written by its own agent and is left as it is
        if not problems or fixed or heading.lower() == "related work" or len(revised) >= 3:
            continue
        checked = await write_section(
            agent.llm_service,
            heading,
            problems,
            topic,
            ledger,
            f"Current text of the section:\n{text[:2000]}\nImprove it to address the points.",
        )
        # keep the old text if the rewrite lost most of it
        if len(checked.text) >= len(text) * 0.6:
            sections[index] = (heading, checked.text)
            support += checked.support
            revised.append(heading)

    rows = draft.get("measurements") or []
    sections = with_measurements(sections, rows)
    body = "\n\n".join(f"## {heading}\n\n{text}" for heading, text in sections)
    note = (
        [f"Revised after review: {', '.join(revised)}."]
        if revised
        else ["The review led to no changes."]
    )
    record = _draft_record(draft["title"], body, ledger, support, note)
    record |= {"sections": [h for h, _ in sections], "revised_sections": revised}
    record["measurements"] = rows
    return common.done(agent, request, record)
