from __future__ import annotations

import asyncio
import concurrent.futures
import json
import logging
import re
from typing import Any

from app.core.run_context import run_cancellable
from app.ai.workflows.state import WorkflowState, WorkflowStatus

logger = logging.getLogger(__name__)

VALID_CAPABILITIES = {
    "codebase_analysis",
    "literature_search",
    "paper_analysis",
    "literature_review",
    "synthesis",
    "gap_identification",
    "outline_generation",
    "academic_writing",
    "citation_validation",
    "peer_review",
    "conference_recommendation",
    "journal_recommendation",
}


def _run_async(coro: Any) -> Any:
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop is not None and loop.is_running():
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
            return executor.submit(asyncio.run, run_cancellable(coro)).result()
    return asyncio.run(run_cancellable(coro))


_WRITING_GOAL = re.compile(
    r"\b(write|draft|generate|prepare|compose)\b.*\b(paper|manuscript|survey|article|report|section)\b",
    re.IGNORECASE | re.DOTALL,
)
_PROJECT_GOAL = re.compile(
    r"\b(project|codebase|repository|repo|code|implementation|benchmarks?|"
    r"(?:my|our|this) (?:app|system|software|model))\b",
    re.IGNORECASE,
)


def paper_pipeline(goal: str, criteria: list[str]) -> list[dict[str, Any]]:
    """The fixed steps for writing a paper: gather evidence, then write.

    Small local models plan unreliably, so the order is not left to them.
    """
    if _PROJECT_GOAL.search(goal):
        steps = [
            ("codebase_analysis", f"Inspect the project and collect evidence for: {goal}"),
            ("literature_search", f"Search academic literature related to: {goal}"),
            ("academic_writing", f"Write from the recorded evidence: {goal}"),
        ]
    else:
        steps = [
            ("literature_search", f"Search academic literature for: {goal}"),
            ("synthesis", f"Synthesize the findings for: {goal}"),
            ("academic_writing", f"Write from the recorded evidence: {goal}"),
        ]

    return [
        {
            "id": f"task_{index}",
            "task_id": f"task_{index}",
            "task_ref": f"task_{index}",
            "objective": objective,
            "required_capabilities": [capability],
            "dependencies": [f"task_{index - 1}"] if index > 1 else [],
            "priority": index,
            "status": "PENDING",
            "input": {"query": goal, "goal": goal, "success_criteria": criteria},
        }
        for index, (capability, objective) in enumerate(steps, start=1)
    ]


_FULL_PAPER = re.compile(
    r"\b(?:full|complete|whole|research|survey|journal|conference)\s+paper\b|"
    r"\bpaper\s+(?:about|on|for|regarding)\b|\bmanuscript\b|\bliterature survey\b",
    re.IGNORECASE,
)
_PART_ONLY = re.compile(r"\b(?:section|paragraph|abstract only|outline only)\b", re.IGNORECASE)


def wants_full_paper(goal: str) -> bool:
    return bool(_FULL_PAPER.search(goal)) and not _PART_ONLY.search(goal)


# the ten specialised agents, in the order their work depends on each other
_TEAM = (
    ("literature_search", "Search the literature"),
    ("paper_analysis", "Analyse each paper"),
    ("literature_review", "Review the literature"),
    ("research_gap_analysis", "Find research gaps"),
    ("outline_generation", "Plan the paper"),
    ("academic_writing", "Write the paper"),
    ("citation_generation", "Check the citations"),
    ("peer_review", "Review the paper"),
    ("academic_writing", "Revise after review"),
    ("conference_recommendation", "Suggest conferences"),
    ("journal_recommendation", "Suggest journals"),
)


def team_pipeline(goal: str, criteria: list[str]) -> list[dict[str, Any]]:
    """The full paper: every specialised agent, each building on the ones before."""
    steps = list(_TEAM)
    if _PROJECT_GOAL.search(goal):
        steps.insert(0, ("codebase_analysis", "Inspect the project and collect evidence"))

    tasks = []
    for index, (capability, objective) in enumerate(steps, start=1):
        task_input: dict[str, Any] = {"goal": goal, "success_criteria": criteria, "team": True}
        if capability == "outline_generation":
            task_input["require_approval"] = True
        if objective.startswith("Revise"):
            task_input["stage"] = "revise"
        if capability == "literature_search":
            task_input |= {"query": goal, "limit": 12}
        tasks.append(
            {
                "id": f"task_{index}",
                "task_id": f"task_{index}",
                "task_ref": f"task_{index}",
                "objective": f"{objective} for: {goal}",
                "required_capabilities": [capability],
                "dependencies": [f"task_{index - 1}"] if index > 1 else [],
                "priority": index,
                "status": "PENDING",
                "input": task_input,
            }
        )
    return tasks


class Planner:
    """Initial goal decomposition and task planner per TDD §22."""

    def __init__(self, llm_service: Any | None = None) -> None:
        self.llm_service = llm_service

    def _decompose_with_llm(
        self, goal: str, success_criteria: list[str]
    ) -> list[dict[str, Any]] | None:
        if self.llm_service is None or getattr(self.llm_service, "provider", "") in {
            "mock",
            "stub",
            "fake",
            "test",
        }:
            return None

        prompt = (
            "Decompose the research goal into 2 to 5 ordered tasks. Return ONLY a JSON array "
            "where each item has keys: objective (string), capability (one of: "
            f"{sorted(VALID_CAPABILITIES)}).\n"
            "Use 'codebase_analysis' first whenever the goal involves analyzing a project, "
            "repository, codebase, implementation, architecture, or running tests/benchmarks.\n"
            f"Goal: {goal}\n"
            f"Success criteria: {success_criteria}"
        )
        try:
            from app.ai.llm.service import extract_json_from_llm

            response = _run_async(
                self.llm_service.generate_text(
                    prompt=prompt,
                    system_prompt="You are a research workflow planner. Output valid JSON array only.",
                )
            )
            items = extract_json_from_llm(response)
            if not isinstance(items, list) or not items:
                return None

            tasks: list[dict[str, Any]] = []
            for idx, item in enumerate(items[:6], start=1):
                if not isinstance(item, dict):
                    continue
                cap = str(item.get("capability", "")).strip()
                obj = str(item.get("objective", "")).strip()
                if cap not in VALID_CAPABILITIES or not obj:
                    continue
                tid = f"task_{idx}"
                tasks.append(
                    {
                        "id": tid,
                        "task_id": tid,
                        "task_ref": tid,
                        "objective": obj,
                        "required_capabilities": [cap],
                        "dependencies": [f"task_{idx - 1}"] if idx > 1 else [],
                        "priority": idx,
                        "status": "PENDING",
                        "input": {"query": goal, "goal": goal, "success_criteria": success_criteria},
                    }
                )
            return tasks or None
        except Exception as exc:
            logger.warning("LLM planning failed; falling back to rule-based planner: %s", exc)
            return None

    def decompose_goal(
        self, goal: str, success_criteria: list[str] | None = None
    ) -> list[dict[str, Any]]:
        """Decompose a research goal into structured, agent-independent task steps

        per TDD §22.1 and §22.3.
        """
        criteria = success_criteria or []
        if wants_full_paper(goal):
            return team_pipeline(goal, criteria)
        if _WRITING_GOAL.search(goal):
            return paper_pipeline(goal, criteria)

        llm_tasks = self._decompose_with_llm(goal, criteria)
        if llm_tasks is not None:
            return llm_tasks

        goal_lower = goal.lower()

        # Check if the goal specifies explicit focused intents
        is_search_only = any(
            kw in goal_lower for kw in ["find literature", "search papers", "literature search"]
        ) and not any(
            kw in goal_lower for kw in ["write", "draft", "review", "journal", "publish"]
        )

        is_review_only = any(
            kw in goal_lower for kw in ["peer review", "evaluate manuscript", "review paper"]
        ) and not any(
            kw in goal_lower for kw in ["search", "write survey", "draft paper"]
        )

        tasks: list[dict[str, Any]] = []

        if is_search_only:
            # Focused Literature Search & Discovery
            t1 = {
                "id": "task_1",
                "task_id": "task_1",
                "task_ref": "task_1",
                "objective": f"Search academic literature for: {goal}",
                "required_capabilities": ["literature_search"],
                "dependencies": [],
                "priority": 1,
                "status": "PENDING",
                "input": {"query": goal, "success_criteria": criteria},
            }
            t2 = {
                "id": "task_2",
                "task_id": "task_2",
                "task_ref": "task_2",
                "objective": f"Analyze retrieved papers and summarize key findings for: {goal}",
                "required_capabilities": ["paper_analysis"],
                "dependencies": ["task_1"],
                "priority": 2,
                "status": "PENDING",
                "input": {"goal": goal, "success_criteria": criteria},
            }
            tasks = [t1, t2]

        elif is_review_only:
            # Focused Review & Assessment
            t1 = {
                "id": "task_1",
                "task_id": "task_1",
                "task_ref": "task_1",
                "objective": f"Verify citations and references for: {goal}",
                "required_capabilities": ["citation_validation"],
                "dependencies": [],
                "priority": 1,
                "status": "PENDING",
                "input": {"goal": goal, "success_criteria": criteria},
            }
            t2 = {
                "id": "task_2",
                "task_id": "task_2",
                "task_ref": "task_2",
                "objective": f"Conduct peer review evaluation and assess manuscript quality for: {goal}",
                "required_capabilities": ["peer_review"],
                "dependencies": ["task_1"],
                "priority": 2,
                "status": "PENDING",
                "input": {"goal": goal, "success_criteria": criteria},
            }
            tasks = [t1, t2]

        else:
            # General / End-to-End Structured Research Plan
            # Step 1: Literature Discovery
            t1 = {
                "id": "task_1",
                "task_id": "task_1",
                "task_ref": "task_1",
                "objective": f"Search academic literature and discover relevant research for: {goal}",
                "required_capabilities": ["literature_search"],
                "dependencies": [],
                "priority": 1,
                "status": "PENDING",
                "input": {"query": goal, "success_criteria": criteria},
            }
            # Step 2: Synthesis & Analysis
            t2 = {
                "id": "task_2",
                "task_id": "task_2",
                "task_ref": "task_2",
                "objective": f"Synthesize literature findings and identify research gaps for: {goal}",
                "required_capabilities": ["synthesis"],
                "dependencies": ["task_1"],
                "priority": 2,
                "status": "PENDING",
                "input": {"goal": goal, "success_criteria": criteria},
            }
            # Step 3: Manuscript Drafting & Writing
            t3 = {
                "id": "task_3",
                "task_id": "task_3",
                "task_ref": "task_3",
                "objective": f"Draft structured research manuscript content and sections for: {goal}",
                "required_capabilities": ["academic_writing"],
                "dependencies": ["task_2"],
                "priority": 3,
                "status": "PENDING",
                "input": {"goal": goal, "success_criteria": criteria},
            }
            # Step 4: Citation Analysis & Quality Review
            t4 = {
                "id": "task_4",
                "task_id": "task_4",
                "task_ref": "task_4",
                "objective": f"Verify citations and evaluate manuscript quality for: {goal}",
                "required_capabilities": ["citation_validation"],
                "dependencies": ["task_3"],
                "priority": 4,
                "status": "PENDING",
                "input": {"goal": goal, "success_criteria": criteria},
            }
            tasks = [t1, t2, t3, t4]

        return tasks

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

        # Decompose goal into structured tasks
        initial_tasks = self.decompose_goal(goal=goal, success_criteria=success_criteria)

        current_plan = {
            "version": 1,
            "goal": goal,
            "success_criteria": success_criteria,
            "tasks": initial_tasks,
        }

        return {
            "current_plan": current_plan,
            "pending_tasks": initial_tasks,
            "status": WorkflowStatus.RUNNING,
        }

