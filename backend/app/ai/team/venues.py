"""The Conference and Journal Recommendation agents.

Venues come from publication records, never from a model's memory, and no
deadline, ranking or acceptance chance is claimed.
"""

from __future__ import annotations

import re
from typing import Any

from app.ai.agents.contracts import AgentRequest, AgentResponse
from app.ai.team import common
from app.ai.tools.contracts import ToolRequest

_CONFERENCE = re.compile(r"conference|proceedings|symposium|workshop", re.IGNORECASE)


def _query(request: AgentRequest) -> str:
    search = common.artifacts(request).get("literature_search_agent") or {}
    return str(search.get("query") or common.topic_of(request))


def _from_found_papers(request: AgentRequest) -> list[dict[str, Any]]:
    """Conferences are patchy in the records, so also count the retrieved papers."""
    counts: dict[str, int] = {}
    for entry in common.of_kind(common.ledger_of(request), "P"):
        venue = str((entry.get("paper") or {}).get("venue") or "")
        if _CONFERENCE.search(venue):
            counts[venue] = counts.get(venue, 0) + 1
    return [{"name": name, "related_works": n, "from_retrieved": True} for name, n in counts.items()]


def _line(venue: dict[str, Any]) -> str:
    if venue.get("from_retrieved"):
        return f"- {venue['name']} — published {venue['related_works']} of the retrieved paper(s)"
    parts = [f"{venue['related_works']} closely matching works since 2018"]
    if venue.get("publisher"):
        parts.append(str(venue["publisher"]))
    if venue.get("citedness"):
        parts.append(f"2-year mean citedness {venue['citedness']:.1f}")
    if venue.get("open_access"):
        parts.append("open access")
    return f"- {venue['name']} — {', '.join(parts)}. {venue.get('url') or ''}".rstrip()


async def recommend(agent: Any, request: AgentRequest, kind: str) -> AgentResponse:
    response = await agent.tool_registry.execute_tool(
        ToolRequest(tool_name="venue_search", agent_id=agent.agent_id, input={"query": _query(request)}),
        allowed_tools=request.allowed_tools,
    )
    venues = [v for v in (response.result.get("venues") or []) if v["type"] == kind]
    # many venues publish plenty and are rarely cited; keep those that are
    cited = [v for v in venues if (v.get("citedness") or 0) >= 1.5]
    venues = (cited if len(cited) >= 3 else venues)[:6]
    if kind == "conference":
        venues += _from_found_papers(request)[: 6 - len(venues)]
    if not venues:
        reason = response.error or f"No {kind} was found in the publication records."
        return common.failed(agent, request, reason)

    text = (
        f"{kind.title()}s that have published work on this topic (source: "
        f"{response.result.get('source', 'OpenAlex')}). "
        "Check scope, deadlines and fees on the venue's own site before submitting.\n\n"
        + "\n".join(_line(v) for v in venues)
    )
    return common.done(
        agent,
        request,
        {
            "recommendation_explanation": text,
            f"recommended_{kind}s": [v["name"] for v in venues],
            "venues": venues,
        },
    )
