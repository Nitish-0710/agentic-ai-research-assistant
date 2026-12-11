from __future__ import annotations

import dataclasses
import enum
from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class WorkflowCreateRequest(BaseModel):
    """Schema for workflow creation request per Phase 11.3 §3."""

    workspace_id: UUID
    goal: str = Field(..., min_length=1)
    success_criteria: list[str] | None = None


class WorkflowExecuteRequest(BaseModel):
    """Schema for executing an existing workflow."""

    max_iterations: int | None = Field(default=None, ge=1, le=100)
    background: bool = Field(default=False)


class WorkflowResumeRequest(BaseModel):
    """Schema for resuming a paused or WAITING_FOR_USER workflow."""

    approved: bool = Field(default=True)
    user_input: str | None = Field(default=None)
    max_iterations: int | None = Field(default=None, ge=1, le=100)
    background: bool = Field(default=True)


class WorkflowRestoreRequest(BaseModel):
    """Schema for workflow state restoration request."""

    iteration: int | None = Field(default=None, ge=0)


def _convert_value_to_json_safe(val: Any) -> Any:
    """Recursively convert enum objects, dataclasses, UUIDs, and datetimes to JSON-safe primitives."""
    if val is None:
        return None
    if isinstance(val, (str, int, float, bool)):
        return val
    if isinstance(val, enum.Enum):
        return val.value
    if isinstance(val, UUID):
        return str(val)
    if isinstance(val, datetime):
        return val.isoformat()
    if dataclasses.is_dataclass(val) and not isinstance(val, type):
        return _convert_value_to_json_safe(dataclasses.asdict(val))
    if isinstance(val, dict):
        return {str(k): _convert_value_to_json_safe(v) for k, v in val.items()}
    if isinstance(val, (list, tuple, set)):
        return [_convert_value_to_json_safe(v) for v in val]
    return str(val)


def serialize_workflow_state(state: dict[str, Any]) -> dict[str, Any]:
    """Safely convert WorkflowState dictionary into a JSON-serializable dictionary."""
    raw_dict = dict(state)
    return _convert_value_to_json_safe(raw_dict)  # type: ignore


class WorkflowReviseRequest(BaseModel):
    instruction: str = Field(min_length=1, max_length=1000)


class WorkflowRevisionDecision(BaseModel):
    accept: bool


class WorkflowExportResponse(BaseModel):
    """Workspace-relative paths of the files an export created."""

    files: list[str]


class WorkflowRead(BaseModel):
    """Schema for workflow read response per Phase 11.3 §5."""

    workflow_id: str
    workspace_id: str
    goal: str
    success_criteria: list[str] = Field(default_factory=list)
    status: str
    iteration: int = 0
    current_plan: dict[str, Any] | None = None
    pending_tasks: list[dict[str, Any]] = Field(default_factory=list)
    completed_tasks: list[dict[str, Any]] = Field(default_factory=list)
    current_task: dict[str, Any] | None = None
    agent_results: list[dict[str, Any]] = Field(default_factory=list)
    observations: list[dict[str, Any]] = Field(default_factory=list)
    evaluations: list[dict[str, Any]] = Field(default_factory=list)
    context: dict[str, Any] | None = None
    total_tokens_used: int = 0
    api_calls_count: int = 0
    awaiting_approval_reason: str | None = None
    pending_approval: dict[str, Any] | None = None
    user_feedback: str | None = None
    pending_revision: dict[str, Any] | None = None
    draft_file: dict[str, str] | None = None

    model_config = ConfigDict(from_attributes=True)


class WorkflowSummary(BaseModel):
    """Lightweight summary item for chat/workflow history listing."""

    workflow_id: str
    workspace_id: str
    goal: str
    status: str
    iteration: int = 0
    created_at: datetime | None = None


class WorkflowListResponse(BaseModel):
    """List of workflows for a workspace."""

    items: list[WorkflowSummary] = Field(default_factory=list)


class CheckpointRead(BaseModel):
    """Schema for workflow checkpoint read response per Phase 11.3 §6."""

    id: str
    workflow_id: str
    iteration: int
    status: str
    created_at: datetime | str | None = None
    state_snapshot: dict[str, Any] | None = None

    model_config = ConfigDict(from_attributes=True)


class CheckpointListResponse(BaseModel):
    """Schema for checkpoint list response."""

    items: list[CheckpointRead]
