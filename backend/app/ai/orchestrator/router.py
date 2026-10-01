from __future__ import annotations

from typing import Any

from app.ai.orchestrator.registry import AgentRegistry
from app.ai.workflows.state import WorkflowState, WorkflowStatus


class AgentRouter:
    """Capability-based agent selector and router per TDD §23 and §24.3."""

    def __init__(self, registry: AgentRegistry) -> None:
        self.registry = registry

    def route_next_task(self, state: WorkflowState) -> dict[str, Any]:
        """Select next task from pending_tasks and assign a matching available agent

        per TDD §23.1 and §24.3.
        """
        current_task = state.get("current_task")
        # If a task is already assigned and waiting to be dispatched, return state as-is
        if current_task is not None:
            return {"status": WorkflowStatus.RUNNING}

        pending_tasks = list(state.get("pending_tasks", []))
        if not pending_tasks:
            return {"status": WorkflowStatus.RUNNING}

        # Take next task to route
        task = dict(pending_tasks.pop(0))
        required_capabilities = task.get("required_capabilities", [])

        # Find candidates using AgentRegistry
        candidates = self.registry.find_candidates(required_capabilities)

        if candidates:
            # Select matching available agent definition
            selected_agent = candidates[0]
            task["assigned_agent_id"] = selected_agent.agent_id
            task["status"] = "ROUTED"
            return {
                "current_task": task,
                "pending_tasks": pending_tasks,
                "status": WorkflowStatus.RUNNING,
            }
        else:
            # Unroutable task: record in observations without inventing default agent/enums
            observations = list(state.get("observations", []))
            observations.append(
                {
                    "unroutable_task": task,
                    "reason": (
                        f"No available agent registered with required capabilities: "
                        f"{required_capabilities}"
                    ),
                }
            )
            return {
                "current_task": None,
                "pending_tasks": pending_tasks,
                "observations": observations,
                "status": WorkflowStatus.RUNNING,
            }
