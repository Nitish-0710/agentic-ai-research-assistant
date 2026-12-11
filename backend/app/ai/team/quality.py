"""The Citation agent and the Reviewer Simulation agent."""

from __future__ import annotations

import re
from typing import Any

from app.ai.agents.citation import format_source_reference, validate_source_metadata
from app.ai.agents.contracts import AgentRequest, AgentResponse
from app.ai.team import common
from app.ai.team.manuscript import NOT_COVERED, split_sections

_ID = re.compile(r"\[([FCPD]\d+)\]")


async def audit_citations(agent: Any, request: AgentRequest) -> AgentResponse:
    """Check every marker in the draft and format the reference list. No model."""
    draft = common.artifacts(request).get("writing_agent") or {}
    if not draft.get("body"):
        return common.failed(agent, request, "There is no draft to check.")
    known = {e["id"]: e for e in common.ledger_of(request)}
    cited = list(dict.fromkeys(_ID.findall(draft["body"])))
    supported = {s["id"] for s in (draft.get("verification") or {}).get("support") or []}

    entries: list[str] = []
    problems = [f"[{i}] matches no recorded evidence" for i in cited if i not in known]
    number = 0
    for evidence_id in cited:
        entry = known.get(evidence_id)
        if not entry or evidence_id[0] in "FC":
            continue
        number += 1
        if paper := entry.get("paper"):
            entries.append(
                format_source_reference(paper, str(request.input.get("style") or "IEEE"), number)[
                    "reference"
                ]
            )
            missing = validate_source_metadata(paper)["missing_fields"]
            if missing:
                problems.append(f"[{evidence_id}] is missing: {', '.join(missing)}")
        else:
            entries.append(f"[{number}] {entry['label']}")

    papers = [i for i in cited if i.startswith("P")]
    summary = (
        f"Checked {len(cited)} citation marker(s): {number} literature reference(s), "
        f"{len(cited) - number} pointing to project files or command output. "
        f"{len(supported & set(papers))} of {len(papers)} cited paper(s) have a matching "
        "passage recorded."
    )
    report = summary
    if entries:
        report += "\n\n## References (IEEE)\n" + "\n".join(entries)
    if problems:
        report += "\n\n## Problems\n" + "\n".join(f"- {p}" for p in problems)
    return common.done(
        agent,
        request,
        {
            "formatted_citations": report,
            "reference_entries": entries,
            "problems": problems,
        },
    )


async def review_paper(agent: Any, request: AgentRequest) -> AgentResponse:
    draft = common.artifacts(request).get("writing_agent") or {}
    if not draft.get("body"):
        return common.failed(agent, request, "There is no draft to review.")
    sections = split_sections(draft["body"])
    names = {heading.lower(): heading for heading, _ in sections}

    # what code can see for itself
    issues: list[dict[str, str]] = []
    for heading, text in sections:
        if text == NOT_COVERED:
            issues.append({"section": heading, "problem": "The section has no content."})
        elif len(text.split()) < 40 and heading.lower() not in ("results", "abstract"):
            issues.append({"section": heading, "problem": "The section is very thin."})
        elif heading.lower() not in ("abstract",) and not _ID.search(text):
            issues.append({"section": heading, "problem": "No statement cites any evidence."})

    reply = await common.ask_json(
        agent.llm_service,
        "You are a strict peer reviewer. Review the paper below.\n"
        'Reply as JSON: {"scores": {"novelty": 1-5, "methodology": 1-5, "clarity": 1-5, '
        '"citations": 1-5}, "summary": "two sentences", "issues": [{"section": "...", '
        '"problem": "..."}]}. Give up to 3 issues, each naming one of these sections: '
        f"{', '.join(names.values())}.\n\n{draft['body'][:7000]}",
    )
    for item in reply.get("issues") or []:
        if isinstance(item, dict) and str(item.get("section", "")).lower() in names:
            issues.append(
                {
                    "section": names[str(item["section"]).lower()],
                    "problem": str(item.get("problem", ""))[:300],
                }
            )
    scores = {
        k: int(v)
        for k, v in (reply.get("scores") or {}).items()
        if isinstance(v, (int, float)) and 1 <= v <= 5
    }

    lines = ["Simulated peer review. The scores are the model's opinion."]
    if reply.get("summary"):
        lines.append(str(reply["summary"]))
    if scores:
        lines.append(" · ".join(f"{k}: {v}/5" for k, v in scores.items()))
    if issues:
        lines.append("## Issues\n" + "\n".join(f"- {i['section']}: {i['problem']}" for i in issues))
    return common.done(
        agent,
        request,
        {"reviewer_comments": "\n\n".join(lines), "issues": issues, "scores": scores},
    )
