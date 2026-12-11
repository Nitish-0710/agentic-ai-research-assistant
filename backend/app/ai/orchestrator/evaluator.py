from __future__ import annotations

import asyncio
import concurrent.futures
import json
import logging
from typing import Any

from app.core.run_context import run_cancellable
from app.ai.workflows.state import WorkflowState, WorkflowStatus

logger = logging.getLogger(__name__)


def _run_async(coro: Any) -> Any:
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop is not None and loop.is_running():
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
            return executor.submit(asyncio.run, run_cancellable(coro)).result()
    return asyncio.run(run_cancellable(coro))


class Evaluator:
    """Workflow-level progress and goal completion evaluator per TDD §33 and §38."""

    def __init__(self, llm_service: Any | None = None) -> None:
        self.llm_service = llm_service

    def _evaluate_with_llm(
        self, goal: str, success_criteria: list[str], evidence_texts: list[str]
    ) -> dict[str, Any] | None:
        if self.llm_service is None or getattr(self.llm_service, "provider", "") in {
            "mock",
            "stub",
            "fake",
            "test",
        }:
            return None

        evidence_preview = "\n---\n".join(evidence_texts[:6])[:3000]
        prompt = (
            "Evaluate if the research goal and success criteria are satisfied by the evidence.\n"
            "Return ONLY JSON with keys: goal_completed (bool), requires_replanning (bool), "
            "needs_user_input (bool), recommendation (string).\n"
            f"Goal: {goal}\n"
            f"Success criteria: {success_criteria}\n"
            f"Evidence:\n{evidence_preview}"
        )
        try:
            from app.ai.llm.service import extract_json_from_llm

            response = _run_async(
                self.llm_service.generate_text(
                    prompt=prompt,
                    system_prompt="You are a strict research workflow evaluator. Output valid JSON only.",
                )
            )
            parsed = extract_json_from_llm(response)
            if isinstance(parsed, dict) and "goal_completed" in parsed:
                return parsed
        except Exception as exc:
            logger.warning("LLM evaluation failed; falling back to heuristic evaluator: %s", exc)
        return None

    def evaluate(self, state: WorkflowState) -> dict[str, Any]:
        """Evaluate workflow state against success criteria, task outcomes, and evidence

        per TDD §33.4, §38.4, and Phase 9.3 requirements.
        """
        if state.get("status") == WorkflowStatus.WAITING_FOR_USER:
            return {
                "status": WorkflowStatus.WAITING_FOR_USER,
            }

        goal = state.get("goal", "")
        success_criteria = list(state.get("success_criteria", []))
        completed_tasks = list(state.get("completed_tasks", []))
        agent_results = list(state.get("agent_results", []))
        observations = list(state.get("observations", []))
        pending_tasks = list(state.get("pending_tasks", []))

        # 1. Check for unroutable task observations (TDD §34.3)
        unroutable_observations = [
            obs
            for obs in observations
            if isinstance(obs, dict) and "unroutable_task" in obs
        ]

        if unroutable_observations:
            # Check if any unroutable task remains unadapted
            unroutable_objs = {
                str(obs.get("unroutable_task", {}).get("objective", ""))
                for obs in unroutable_observations
                if isinstance(obs.get("unroutable_task"), dict)
            }
            unadapted_exist = any(
                not obj.startswith("Adapted:") and f"Adapted: {obj}" not in unroutable_objs
                for obj in unroutable_objs
            )

            if not unadapted_exist and not pending_tasks:
                eval_record = {
                    "goal_completed": False,
                    "requires_replanning": False,
                    "completed_criteria": [],
                    "unmet_criteria": success_criteria,
                    "observations": [
                        f"Unroutable task limit reached: {obs.get('reason', 'No compatible agent available')}"
                        for obs in unroutable_observations
                    ],
                    "recommendations": [
                        "Workflow failed: all candidate tasks and adaptations remain unroutable."
                    ],
                }
                evaluations = list(state.get("evaluations", []))
                evaluations.append(eval_record)
                return {
                    "evaluations": evaluations,
                    "status": WorkflowStatus.FAILED,
                }

            eval_record = {
                "goal_completed": False,
                "requires_replanning": True,
                "completed_criteria": [],
                "unmet_criteria": success_criteria,
                "observations": [
                    f"Unroutable task encountered: {obs.get('reason', 'No compatible agent available')}"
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

        # 2. Extract evidence and result contents from agent results & completed tasks
        evidence_texts: list[str] = []
        successful_executions_count = 0

        for res in agent_results:
            # Handle AgentResponse objects or deserialized dict results
            if hasattr(res, "status") and str(getattr(res, "status")) in (
                "COMPLETED",
                "ExecutionStatus.COMPLETED",
                "200",
            ):
                successful_executions_count += 1
            elif isinstance(res, dict) and str(res.get("status", "")).upper() in (
                "COMPLETED",
                "SUCCESS",
                "200",
            ):
                successful_executions_count += 1

            # Extract text/content representations
            if hasattr(res, "result"):
                res_content = res.result
            elif isinstance(res, dict):
                res_content = (
                    res.get("result")
                    or res.get("output")
                    or res.get("output_data")
                    or ""
                )
            else:
                res_content = str(res)

            if isinstance(res_content, dict):
                evidence_texts.append(
                    " ".join(str(v) for v in res_content.values()).lower()
                )
            elif isinstance(res_content, str):
                evidence_texts.append(res_content.lower())
            elif isinstance(res_content, list):
                evidence_texts.append(
                    " ".join(str(item) for item in res_content).lower()
                )

            # Extract evidence field if present
            ev_list = (
                getattr(res, "evidence", None)
                if hasattr(res, "evidence")
                else (res.get("evidence") if isinstance(res, dict) else None)
            )
            if ev_list and isinstance(ev_list, list):
                for item in ev_list:
                    if isinstance(item, dict):
                        evidence_texts.append(
                            " ".join(str(v) for v in item.values()).lower()
                        )
                    else:
                        evidence_texts.append(str(item).lower())

        # Completed task objectives describe planned work, not evidence
        # that the work actually achieved the success criterion.
        combined_evidence = " ".join(evidence_texts)

        # 3. Evaluate success criteria satisfaction based on evidence
        completed_criteria: list[str] = []
        unmet_criteria: list[str] = []

        if success_criteria:
            for criterion in success_criteria:
                crit_lower = criterion.lower()
                crit_words = [w for w in crit_lower.split() if len(w) > 3]
                matches_full = crit_lower in combined_evidence
                matches_keywords = len(crit_words) > 0 and all(
                    w in combined_evidence for w in crit_words
                )

                if matches_full or matches_keywords:
                    completed_criteria.append(criterion)
                else:
                    unmet_criteria.append(criterion)
        else:
            if completed_tasks and successful_executions_count > 0:
                completed_criteria = [f"Complete goal: {goal}"]
            else:
                unmet_criteria = [f"Complete goal: {goal}"]

        # 4. Determine goal completion & replanning requirements
        # Core Rule: A completed task does NOT automatically complete the goal if tasks remain pending!
        has_pending_tasks = len(pending_tasks) > 0
        all_criteria_met = (
            len(completed_criteria) > 0 and len(unmet_criteria) == 0
        )

        if has_pending_tasks:
            # Execution is still in progress across multiple tasks
            goal_completed = False
            requires_replanning = False
        else:
            # All tasks in the current plan have been processed
            prior_evals = state.get("evaluations", [])
            draft_written = any(
                str(getattr(res, "agent_id", "")) == "writing_agent"
                and str(getattr(res, "status", "")).endswith("COMPLETED")
                for res in agent_results
            ) and not success_criteria
            if draft_written:
                # The draft was checked in code; do not ask a small model to judge it.
                goal_completed = True
                requires_replanning = False
            else:
                llm_verdict = self._evaluate_with_llm(goal, success_criteria, evidence_texts)
                if llm_verdict is not None:
                    goal_completed = bool(llm_verdict.get("goal_completed", True))
                    requires_replanning = bool(
                        llm_verdict.get("requires_replanning", False)
                    ) and not goal_completed
                elif all_criteria_met and (
                    len(completed_tasks) > 0 or successful_executions_count > 0
                ):
                    goal_completed = True
                    requires_replanning = False
                else:
                    goal_completed = False
                    requires_replanning = True
            gave_up = len(prior_evals) >= 4 and not goal_completed

        eval_record = {
            "goal_completed": goal_completed,
            "requires_replanning": requires_replanning,
            "completed_criteria": completed_criteria,
            "unmet_criteria": unmet_criteria,
            "observations": [
                f"Evaluated goal '{goal}'. Processed {len(completed_tasks)} completed task(s), "
                f"{len(pending_tasks)} pending task(s), and {len(agent_results)} agent result(s)."
            ],
            "recommendations": (
                ["Goal satisfied; proceed to workflow completion."]
                if goal_completed
                else (
                    ["Replan workflow to satisfy unmet criteria."]
                    if requires_replanning
                    else ["Continue executing pending plan tasks."]
                )
            ),
        }

        evaluations = list(state.get("evaluations", []))
        evaluations.append(eval_record)

        if goal_completed:
            status = WorkflowStatus.COMPLETED
        elif not has_pending_tasks and gave_up:
            eval_record["recommendations"] = [
                "Stopped after repeated attempts without meeting the goal."
            ]
            status = WorkflowStatus.FAILED
        elif requires_replanning:
            status = WorkflowStatus.REPLANNING
        else:
            status = WorkflowStatus.EVALUATING

        return {
            "evaluations": evaluations,
            "status": status,
        }
