from __future__ import annotations

import copy
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from app.ai.workflows.hydration import hydrate_state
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
    """Coherent checkpoint boundary for saving and restoring workflow execution progress

    both in-memory and in PostgreSQL per TDD §3.11, §31.6, and §54.8.
    """

    def __init__(
        self,
        persistence_service: Any | None = None,
        session: Any | None = None,
    ) -> None:
        self._checkpoints: dict[str, list[WorkflowCheckpoint]] = {}
        if persistence_service is not None:
            self.persistence_service = persistence_service
        elif session is not None:
            from app.ai.workflows.persistence import WorkflowPersistenceService

            self.persistence_service = WorkflowPersistenceService(session=session)
        else:
            self.persistence_service = None

    def save_checkpoint(
        self, workflow_id: str, state: WorkflowState
    ) -> WorkflowCheckpoint:
        """Capture an isolated snapshot of the current workflow state."""
        iteration = state.get("iteration", 0)
        status_val = str(state.get("status", "UNKNOWN"))
        snapshot = copy.deepcopy(dict(state))

        checkpoint_id = str(uuid.uuid4())

        # If persistence is configured, route database save FIRST without swallowing errors
        if self.persistence_service is not None:
            cp_model = self.persistence_service.persist_checkpoint(
                workflow_id=workflow_id,
                state=state,
                checkpoint_id=checkpoint_id,
            )
            if cp_model is not None and getattr(cp_model, "id", None):
                checkpoint_id = str(cp_model.id)

        checkpoint = WorkflowCheckpoint(
            id=checkpoint_id,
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
        if history:
            if iteration is not None:
                for cp in history:
                    if cp.iteration == iteration:
                        return cp
            else:
                return history[-1]

        # If not in memory and persistence service is configured, retrieve via persistence boundary
        if self.persistence_service is not None:
            db_cp = self.persistence_service.get_checkpoint(workflow_id, iteration)
            if db_cp is not None:
                if workflow_id not in self._checkpoints:
                    self._checkpoints[workflow_id] = []
                self._checkpoints[workflow_id].append(db_cp)
                return db_cp

        return None

    def list_checkpoints(self, workflow_id: str) -> list[WorkflowCheckpoint]:
        """List all captured checkpoints for a given workflow in chronological order."""
        in_mem = list(self._checkpoints.get(workflow_id, []))
        if in_mem:
            return in_mem

        if self.persistence_service is not None:
            db_cps = self.persistence_service.list_checkpoints(workflow_id)
            if db_cps:
                self._checkpoints[workflow_id] = list(db_cps)
            return db_cps

        return []

    def restore_state(
        self, workflow_id: str, iteration: int | None = None
    ) -> WorkflowState | None:
        """Restore and return a deep copy of a checkpointed WorkflowState."""
        checkpoint = self.get_checkpoint(workflow_id, iteration)
        if checkpoint is None:
            return None
        return hydrate_state(checkpoint.state_snapshot)
