from __future__ import annotations

from typing import Any

from app.ai.workflows.state import WorkflowState, WorkflowStatus


class Evaluator:
    """Workflow-level progress and goal completion evaluator per TDD §33 and §38."""

    def evaluate(self, state: WorkflowState) -> dict[str, Any]:
        """Evaluate workflow state against success criteria and task outcomes

        per TDD §33.4 and §38.4.
        """
        goal = state.get("goal", "")
        success_criteria = list(state.get("success_criteria", []))
        completed_tasks = list(state.get("completed_tasks", []))
        agent_results = list(state.get("agent_results", []))
        observations = list(state.get("observations", []))
        pending_tasks = list(state.get("pending_tasks", []))

        # Check for unroutable task observations (TDD §34.3)
        unroutable_observations = [
            obs
            for obs in observations
            if isinstance(obs, dict) and "unroutable_task" in obs
        ]

        if unroutable_observations:
            eval_record = {
                "goal_completed": False,
                "requires_replanning": True,
                "completed_criteria": [],
                "unmet_criteria": success_criteria,
                "observations": [
                    f"Unroutable task encountered: {obs.get('reason')}"
                    for obs in unroutable_observations
                ],
                "recommendations": [
                    "Replan workflow to address unroutable task requirements."
                ],
            }
            evaluations = list(state.get("evaluations", []))
            evaluations.append(eval_record)
            return {
                "evaluations": evaluations,
                "status": WorkflowStatus.REPLANNING,
            }

        # Check success criteria satisfaction
        completed_criteria: list[str] = []
        unmet_criteria: list[str] = []

        if success_criteria:
            results_text = " ".join(
                str(res.result) if hasattr(res, "result") else str(res)
                for res in agent_results
            ).lower()

            for criterion in success_criteria:
                if criterion.lower() in results_text or any(
                    criterion.lower() in str(task.get("objective", "")).lower()
                    for task in completed_tasks
                ):
                    completed_criteria.append(criterion)
                else:
                    unmet_criteria.append(criterion)

            goal_completed = len(completed_criteria) == len(success_criteria)
        else:
            goal_completed = len(completed_tasks) > 0 and len(pending_tasks) == 0

        requires_replanning = False
        if (
            not goal_completed
            and len(pending_tasks) == 0
            and len(completed_tasks) > 0
            and unmet_criteria
        ):
            requires_replanning = True

        eval_record = {
            "goal_completed": goal_completed,
            "requires_replanning": requires_replanning,
            "completed_criteria": completed_criteria,
            "unmet_criteria": unmet_criteria,
            "observations": [
                f"Evaluated goal '{goal}'. Processed {len(agent_results)} agent result(s)."
            ],
            "recommendations": [],
        }

        evaluations = list(state.get("evaluations", []))
        evaluations.append(eval_record)

        if goal_completed:
            status = WorkflowStatus.COMPLETED
        elif requires_replanning:
            status = WorkflowStatus.REPLANNING
        else:
            status = WorkflowStatus.EVALUATING

        return {
            "evaluations": evaluations,
            "status": status,
        }
