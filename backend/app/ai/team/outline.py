"""The Outline Generation agent, and the text form the owner edits and approves."""

from __future__ import annotations

import re
from typing import Any

from app.ai.agents.contracts import AgentRequest, AgentResponse
from app.ai.team import common

PROJECT_SECTIONS = (
    "Introduction",
    "Related Work",
    "Methodology",
    "Results",
    "Discussion",
    "Conclusion",
)
SURVEY_SECTIONS = (
    "Introduction",
    "Themes in the Literature",
    "Comparison of Approaches",
    "Open Challenges",
    "Conclusion",
)


def to_text(outline: dict[str, Any]) -> str:
    lines = [f"# {outline['title']}"]
    for section in outline["sections"]:
        lines.append(f"\n## {section['heading']}")
        lines += [f"- {point}" for point in section["points"]]
    return "\n".join(lines)


def from_text(text: str, fallback_title: str) -> dict[str, Any]:
    """Read an outline the owner may have edited: '# title', '## heading', '- point'."""
    outline: dict[str, Any] = {"title": fallback_title, "sections": []}
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("## "):
            outline["sections"].append({"heading": line[3:].strip(), "points": []})
        elif line.startswith("# "):
            outline["title"] = line[2:].strip() or fallback_title
        elif line.startswith(("-", "*", "•")) and outline["sections"]:
            outline["sections"][-1]["points"].append(line[1:].strip())
    return outline


def _plain_title(goal: str) -> str:
    from app.ai.export.manuscript import title_from_goal

    return title_from_goal(goal)


async def make_outline(agent: Any, request: AgentRequest) -> AgentResponse:
    done = common.artifacts(request)
    ledger = common.ledger_of(request)
    project = bool(common.of_kind(ledger, "FC"))
    headings = PROJECT_SECTIONS if project else SURVEY_SECTIONS
    gaps = (done.get("research_gap_agent") or {}).get("gaps", "")
    review = (done.get("literature_review_agent") or {}).get("review", "")
    project_text, _ = common.evidence_block(common.of_kind(ledger, "FC"), budget=2500)
    goal = common.topic_of(request)

    reply = await common.ask_json(
        agent.llm_service,
        f"Plan a research paper for this request: {goal}\n\n"
        + (f"The project:\n{project_text}\n\n" if project else "")
        + f"Literature review:\n{review[:1500]}\n\nResearch gaps:\n{gaps[:800]}\n\n"
        'Reply as JSON: {"title": "...", "sections": {'
        + ", ".join(f'"{h}": ["point", "point"]' for h in headings)
        + "}}. Give 2 or 3 short points per section. Only plan what the material supports.",
    )
    planned = reply.get("sections") if isinstance(reply.get("sections"), dict) else {}
    title = re.sub(r"\s+", " ", str(reply.get("title") or "")).strip(" .\"") or _plain_title(goal)
    outline = {
        "title": title[:150],
        "sections": [
            {
                "heading": heading,
                "points": [str(p) for p in (planned.get(heading) or [])][:4]
                or [f"Cover the {heading.lower()} using the recorded evidence"],
            }
            for heading in headings
        ],
    }
    return common.done(
        agent,
        request,
        {
            "outline": to_text(outline),
            "plan": outline,
            "needs_outline_approval": bool(request.input.get("require_approval")),
        },
    )
