from __future__ import annotations

import enum
from typing import Any, TypedDict


class WorkflowStatus(enum.StrEnum):
    """Workflow lifecycle status per TDD §54.3."""

    PENDING = "PENDING"
    PLANNING = "PLANNING"
    RUNNING = "RUNNING"
    EVALUATING = "EVALUATING"
    REPLANNING = "REPLANNING"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    FAILED = "FAILED"


class WorkflowState(TypedDict, total=False):
    """Shared workflow state operated on by workflow nodes per TDD §3.6 and §31.3."""

    workflow_id: str
    workspace_id: str | None
    goal: str
    success_criteria: list[str]
    current_plan: dict[str, Any] | Any
    pending_tasks: list[Any]
    completed_tasks: list[Any]
    current_task: dict[str, Any] | Any
    agent_results: list[Any]
    observations: list[Any]
    evaluations: list[Any]
    context: Any
    iteration: int
    status: WorkflowStatus | str


def create_initial_workflow_state(
    workflow_id: str,
    goal: str,
    success_criteria: list[str] | None = None,
    workspace_id: str | None = None,
) -> WorkflowState:
    """Initialize a fresh WorkflowState dictionary with standard defaults per TDD §31.3."""
    return WorkflowState(
        workflow_id=workflow_id,
        workspace_id=workspace_id,
        goal=goal,
        success_criteria=success_criteria or [],
        current_plan=None,
        pending_tasks=[],
        completed_tasks=[],
        current_task=None,
        agent_results=[],
        observations=[],
        evaluations=[],
        iteration=0,
        status=WorkflowStatus.PENDING,
    )
