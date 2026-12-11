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
    WAITING_FOR_USER = "WAITING_FOR_USER"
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
    total_tokens_used: int
    api_calls_count: int
    awaiting_approval_reason: str | None
    pending_approval: dict[str, Any] | None
    user_feedback: str | None
    # a proposed change to the draft, waiting to be accepted or discarded
    pending_revision: dict[str, Any] | None
    draft_file: dict[str, str] | None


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
        total_tokens_used=0,
        api_calls_count=0,
        awaiting_approval_reason=None,
        pending_approval=None,
        user_feedback=None,
        pending_revision=None,
        draft_file=None,
    )
