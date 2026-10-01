from __future__ import annotations

from typing import Any

from app.ai.workflows.state import WorkflowState, WorkflowStatus


class Replanner:
    """Observation-driven workflow plan and task replanner per TDD §34."""

    def replan(self, state: WorkflowState) -> dict[str, Any]:
        """Modify research strategy and update pending tasks based on observations and evaluation

        per TDD §34.2, §34.4, §34.6, and Phase 9.4 requirements.
        """
        raw_plan = state.get("current_plan")
        current_plan = dict(raw_plan) if isinstance(raw_plan, dict) else {}
        pending_tasks = list(state.get("pending_tasks", []))
        completed_tasks = list(state.get("completed_tasks", []))
        observations = list(state.get("observations", []))
        evaluations = list(state.get("evaluations", []))

        # 1. Update plan versioning per TDD §34.6 (version 1 -> version 2 -> version 3...)
        plan_version = current_plan.get("version", 1) + 1
        current_plan["version"] = plan_version
        current_plan["plan_id"] = f"Plan v{plan_version}"

        new_pending_tasks: list[dict[str, Any]] = []
        seen_task_ids: set[str] = set()

        # Helper to add pending task without duplication
        def add_pending_task(task_dict: dict[str, Any]) -> None:
            t_id = str(task_dict.get("task_id") or task_dict.get("id") or "")
            t_obj = str(task_dict.get("objective", "")).strip().lower()
            key = t_id if t_id else t_obj
            if key and key not in seen_task_ids:
                seen_task_ids.add(key)
                new_pending_tasks.append(task_dict)

        # Preserve existing valid pending tasks first
        for t in pending_tasks:
            if isinstance(t, dict):
                add_pending_task(dict(t))

        # 2. Handle unroutable task observations by adapting them (TDD §34.3)
        unroutable_observations = [
            obs
            for obs in observations
            if isinstance(obs, dict) and "unroutable_task" in obs
        ]
        for obs in unroutable_observations:
            unroutable_task = obs.get("unroutable_task")
            if unroutable_task and isinstance(unroutable_task, dict):
                task_copy = dict(unroutable_task)
                orig_obj = str(task_copy.get("objective", ""))
                if not orig_obj.startswith("Adapted:"):
                    task_copy["objective"] = f"Adapted: {orig_obj}"
                task_copy["status"] = "PENDING"
                add_pending_task(task_copy)

        # 3. Evaluation-driven replanning for unmet criteria
        latest_eval = evaluations[-1] if evaluations else {}
        if isinstance(latest_eval, dict):
            unmet_criteria = latest_eval.get("unmet_criteria", [])
            goal_completed = latest_eval.get("goal_completed", False)

            if unmet_criteria and not goal_completed:
                for idx, criterion in enumerate(unmet_criteria):
                    crit_str = str(criterion)
                    crit_lower = crit_str.lower()

                    # Check if an existing or pending task already directly addresses this criterion
                    already_addressed = any(
                        crit_lower in str(t.get("objective", "")).lower()
                        for t in new_pending_tasks
                    )

                    if not already_addressed:
                        # Infer capabilities based on criterion domain intent
                        capabilities = ["synthesis"]
                        if any(
                            kw in crit_lower
                            for kw in ["search", "find", "literature", "paper"]
                        ):
                            capabilities = ["literature_search"]
                        elif any(
                            kw in crit_lower
                            for kw in ["write", "draft", "manuscript", "section"]
                        ):
                            capabilities = ["academic_writing"]
                        elif any(kw in crit_lower for kw in ["citation", "reference"]):
                            capabilities = ["citation_validation"]
                        elif any(
                            kw in crit_lower
                            for kw in ["review", "evaluate", "peer review"]
                        ):
                            capabilities = ["peer_review"]

                        task_ref_id = f"task_replan_v{plan_version}_{idx + 1}"
                        adapted_task = {
                            "id": task_ref_id,
                            "task_id": task_ref_id,
                            "task_ref": task_ref_id,
                            "objective": f"Address unmet criterion: {crit_str}",
                            "required_capabilities": capabilities,
                            "dependencies": [
                                str(t.get("task_id") or t.get("id"))
                                for t in completed_tasks
                                if isinstance(t, dict)
                                and (t.get("task_id") or t.get("id"))
                            ],
                            "priority": len(completed_tasks)
                            + len(new_pending_tasks)
                            + 1,
                            "status": "PENDING",
                            "input": {
                                "unmet_criterion": crit_str,
                                "goal": state.get("goal", ""),
                                "success_criteria": state.get("success_criteria", []),
                            },
                        }
                        add_pending_task(adapted_task)

        current_plan["tasks"] = new_pending_tasks

        return {
            "current_plan": current_plan,
            "pending_tasks": new_pending_tasks,
            "status": WorkflowStatus.RUNNING,
        }
