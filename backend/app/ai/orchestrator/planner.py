from __future__ import annotations

from typing import Any

from app.ai.workflows.state import WorkflowState, WorkflowStatus


class Planner:
    """Initial goal decomposition and task planner per TDD §22."""

    def decompose_goal(
        self, goal: str, success_criteria: list[str] | None = None
    ) -> list[dict[str, Any]]:
        """Decompose a research goal into structured, agent-independent task steps

        per TDD §22.1 and §22.3.
        """
        criteria = success_criteria or []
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

