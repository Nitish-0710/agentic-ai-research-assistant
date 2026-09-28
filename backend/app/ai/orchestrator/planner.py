from __future__ import annotations

from typing import Any

from app.ai.workflows.state import WorkflowState, WorkflowStatus


class Planner:
    """Initial goal decomposition and task planner per TDD §22."""

    def create_initial_plan(self, state: WorkflowState) -> dict[str, Any]:
        """Decompose initial workflow goal into structured task items and update state

        per TDD §22.1 and §22.4.
        """
        # If pending_tasks are already populated (e.g., pre-planned by caller or
        # set prior to workflow execution), preserve them and advance to RUNNING
        # without overwriting the task queue.
        if state.get("pending_tasks"):
            return {"status": WorkflowStatus.RUNNING}

        status = state.get("status", WorkflowStatus.PENDING)

        # If already planned or running, return current status without mutating plan
        if state.get("current_plan") and status not in (
            WorkflowStatus.PENDING,
            WorkflowStatus.PLANNING,
        ):
            return {}

        goal = state.get("goal", "")
        success_criteria = state.get("success_criteria", [])

        # Construct initial plan task item matching TDD §22.1 structure
        initial_tasks: list[dict[str, Any]] = [
            {
                "task_id": "task_1",
                "objective": goal,
                "required_capabilities": [],
                "input": {"success_criteria": success_criteria},
            }
        ]

        current_plan = {
            "goal": goal,
            "success_criteria": success_criteria,
            "tasks": initial_tasks,
        }

        return {
            "current_plan": current_plan,
            "pending_tasks": initial_tasks,
            "status": WorkflowStatus.RUNNING,
        }
