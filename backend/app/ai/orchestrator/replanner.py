from __future__ import annotations

from typing import Any

from app.ai.workflows.state import WorkflowState, WorkflowStatus


class Replanner:
    """Observation-driven workflow plan and task replanner per TDD §34."""

    def replan(self, state: WorkflowState) -> dict[str, Any]:
        """Modify research strategy and update pending tasks based on observations and evaluation

        per TDD §34.2, §34.4, and §34.6.
        """
        raw_plan = state.get("current_plan")
        current_plan = dict(raw_plan) if isinstance(raw_plan, dict) else {}
        pending_tasks = list(state.get("pending_tasks", []))
        observations = list(state.get("observations", []))
        evaluations = list(state.get("evaluations", []))

        latest_eval = evaluations[-1] if evaluations else {}
        unmet_criteria = (
            latest_eval.get("unmet_criteria", [])
            if isinstance(latest_eval, dict)
            else []
        )

        # Update plan versioning per TDD §34.6
        plan_version = current_plan.get("version", 1) + 1
        current_plan["version"] = plan_version
        current_plan["plan_id"] = f"Plan v{plan_version}"

        new_pending_tasks = list(pending_tasks)

        # Handle unroutable task observations by adapting them
        unroutable_observations = [
            obs
            for obs in observations
            if isinstance(obs, dict) and "unroutable_task" in obs
        ]
        for obs in unroutable_observations:
            unroutable_task = obs.get("unroutable_task")
            if unroutable_task and isinstance(unroutable_task, dict):
                task_copy = dict(unroutable_task)
                # Preserve existing capabilities per requirements
                task_copy["objective"] = f"Adapted: {task_copy.get('objective', '')}"
                new_pending_tasks.append(task_copy)

        current_plan["tasks"] = new_pending_tasks

        return {
            "current_plan": current_plan,
            "pending_tasks": new_pending_tasks,
            "status": WorkflowStatus.RUNNING,
        }
