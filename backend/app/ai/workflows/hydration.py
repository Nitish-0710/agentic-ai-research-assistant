"""Turn a JSON checkpoint snapshot back into the typed objects the graph expects."""

from __future__ import annotations

import copy
from dataclasses import fields
from typing import Any

from app.ai.agents.contracts import AgentResponse, ExecutionStatus
from app.ai.workflows.state import WorkflowState, WorkflowStatus
from app.platform.context_manager.contracts import ContextPackage


def _known_fields(cls: type, data: dict[str, Any]) -> dict[str, Any]:
    names = {f.name for f in fields(cls)}
    return {key: value for key, value in data.items() if key in names}


def _hydrate_response(item: Any) -> Any:
    if not isinstance(item, dict):
        return item
    try:
        response = AgentResponse(**_known_fields(AgentResponse, item))
        response.status = ExecutionStatus(response.status)
    except (TypeError, ValueError):
        return item
    return response


def hydrate_state(snapshot: dict[str, Any]) -> WorkflowState:
    state = copy.deepcopy(dict(snapshot))

    context = state.get("context")
    if isinstance(context, dict):
        state["context"] = ContextPackage(**_known_fields(ContextPackage, context))

    results = state.get("agent_results")
    if isinstance(results, list):
        state["agent_results"] = [_hydrate_response(item) for item in results]

    status = state.get("status")
    if status in {member.value for member in WorkflowStatus}:
        state["status"] = WorkflowStatus(status)

    return WorkflowState(**state)  # type: ignore[typeddict-item]
