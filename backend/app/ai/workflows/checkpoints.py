from __future__ import annotations

import copy
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from app.ai.workflows.state import WorkflowState


@dataclass
class WorkflowCheckpoint:
    """Represents a recoverable workflow state checkpoint per TDD §54.8."""

    id: str
    workflow_id: str
    iteration: int
    state_snapshot: dict[str, Any]
    status: str
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


class WorkflowCheckpointer:
    """Coherent in-memory checkpoint boundary for saving and restoring

    workflow execution progress per TDD §3.11, §31.6, and §54.8.
    """

    def __init__(self) -> None:
        self._checkpoints: dict[str, list[WorkflowCheckpoint]] = {}

    def save_checkpoint(
        self, workflow_id: str, state: WorkflowState
    ) -> WorkflowCheckpoint:
        """Capture an isolated snapshot of the current workflow state."""
        iteration = state.get("iteration", 0)
        status_val = str(state.get("status", "UNKNOWN"))

        # Deep copy state snapshot to prevent future in-place mutations
        snapshot = copy.deepcopy(dict(state))

        checkpoint = WorkflowCheckpoint(
            id=str(uuid.uuid4()),
            workflow_id=workflow_id,
            iteration=iteration,
            state_snapshot=snapshot,
            status=status_val,
        )

        if workflow_id not in self._checkpoints:
            self._checkpoints[workflow_id] = []

        self._checkpoints[workflow_id].append(checkpoint)
        return checkpoint

    def get_checkpoint(
        self, workflow_id: str, iteration: int | None = None
    ) -> WorkflowCheckpoint | None:
        """Retrieve a specific checkpoint by iteration, or the latest checkpoint."""
        history = self._checkpoints.get(workflow_id, [])
        if not history:
            return None

        if iteration is not None:
            for cp in history:
                if cp.iteration == iteration:
                    return cp
            return None

        return history[-1]

    def list_checkpoints(self, workflow_id: str) -> list[WorkflowCheckpoint]:
        """List all captured checkpoints for a given workflow in chronological order."""
        return list(self._checkpoints.get(workflow_id, []))

    def restore_state(
        self, workflow_id: str, iteration: int | None = None
    ) -> WorkflowState | None:
        """Restore and return a deep copy of a checkpointed WorkflowState."""
        checkpoint = self.get_checkpoint(workflow_id, iteration)
        if checkpoint is None:
            return None
        return WorkflowState(**copy.deepcopy(checkpoint.state_snapshot))
