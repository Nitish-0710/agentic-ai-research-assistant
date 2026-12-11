from __future__ import annotations

import logging
import re
from typing import Any

from app.ai.agents.contracts import AgentRequest, AgentResponse, ExecutionStatus
from app.ai.evidence.ledger import render, select_for_prompt
from app.ai.evidence.verify import Verification, verify
from app.ai.llm.service import extract_json_from_llm

logger = logging.getLogger(__name__)

EDITOR = (
    "You are a careful academic author. Report only what the supplied evidence "
    "supports, in clear formal prose. Output only the requested text."
)


def in_team(request: AgentRequest) -> bool:
    return bool(request.input.get("team"))


def ledger_of(request: AgentRequest) -> list[dict[str, Any]]:
    return list(request.context.metadata.get("evidence") or [])


def artifacts(request: AgentRequest) -> dict[str, dict[str, Any]]:
    """The latest result of every agent that has already worked on this paper."""
    return dict(request.context.metadata.get("artifacts") or {})


def topic_of(request: AgentRequest) -> str:
    return str(request.input.get("goal") or request.objective)


def sources_in(ledger: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Entries that are literature: found papers and pages of the owner's PDFs."""
    return [e for e in ledger if e["id"][0] == "P" or e.get("page")]


def of_kind(ledger: list[dict[str, Any]], kinds: str) -> list[dict[str, Any]]:
    return [e for e in ledger if e["id"][0] in kinds]


def evidence_block(ledger: list[dict[str, Any]], budget: int = 6000) -> tuple[str, list]:
    shown = select_for_prompt(ledger, budget=budget)
    return render(shown) or "(no evidence)", shown


def done(
    agent: Any,
    request: AgentRequest,
    result: dict[str, Any],
    warnings: list[str] | None = None,
) -> AgentResponse:
    return AgentResponse(
        execution_id=request.execution_id,
        agent_id=agent.agent_id,
        status=ExecutionStatus.COMPLETED,
        result=result,
        warnings=warnings or [],
    )


def failed(agent: Any, request: AgentRequest, reason: str) -> AgentResponse:
    return AgentResponse(
        execution_id=request.execution_id,
        agent_id=agent.agent_id,
        status=ExecutionStatus.FAILED,
        result={},
        error=reason,
    )


_PREAMBLE = re.compile(r"\A\s*(?:sure|certainly|okay|here(?: is|'s| are))\b[^\n]*:\s*\n", re.IGNORECASE)


async def ask(llm: Any, prompt: str, system: str = EDITOR) -> str:
    reply = str(await llm.generate_text(prompt=prompt, system_prompt=system))
    return _PREAMBLE.sub("", reply).strip()


async def ask_json(llm: Any, prompt: str) -> dict[str, Any]:
    """A JSON object from the model, or {} when it does not produce one."""
    reply = await ask(llm, prompt, "You reply with one valid JSON object and nothing else.")
    try:
        parsed = extract_json_from_llm(reply)
    except ValueError:
        logger.warning("Model did not return JSON")
        return {}
    return parsed if isinstance(parsed, dict) else {}


async def write_checked(
    llm: Any,
    prompt: str,
    shown: list[dict[str, Any]],
    given_text: str,
    check_claims: bool = True,
) -> Verification:
    """Draft, check in code, and give the model one chance to repair."""
    first = verify(await ask(llm, prompt), shown, given_text, check_claims)
    if first.clean and first.text:
        return first
    problems = "\n".join(f"- {fault}" for fault in first.faults[:8])
    second = verify(
        await ask(
            llm,
            f"{prompt}\n\nYour previous attempt had these errors:\n{problems}\n"
            "Write it again without them.",
        ),
        shown,
        given_text,
        check_claims,
    )
    better = second.text and (not first.text or len(second.faults) < len(first.faults))
    return second if better else first
