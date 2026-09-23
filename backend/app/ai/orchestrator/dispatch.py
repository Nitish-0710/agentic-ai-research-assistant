from __future__ import annotations

import asyncio
import concurrent.futures
from typing import Any

from app.ai.agents.contracts import AgentRequest
from app.ai.orchestrator.registry import AgentRegistry
from app.ai.orchestrator.validator import OutputValidator
from app.ai.workflows.state import WorkflowState, WorkflowStatus
from app.platform.context_manager.contracts import ContextPackage


def _run_coroutine(coro: Any) -> Any:
    """Run a coroutine to completion synchronously across different event loop contexts."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop is not None and loop.is_running():
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(asyncio.run, coro)
            return future.result()
    else:
        return asyncio.run(coro)


class AgentDispatcher:
    """Agent request dispatcher and response validator bridge per TDD §24 and §30."""

    def __init__(
        self,
        registry: AgentRegistry,
        validator: OutputValidator | None = None,
    ) -> None:
        self.registry = registry
        self.validator = validator or OutputValidator()

    def dispatch_task(self, state: WorkflowState) -> dict[str, Any]:
        """Construct AgentRequest, execute assigned agent, validate response, and update state

        per TDD §24.1, §24.6, and §30.3.
        """
        current_task = state.get("current_task")
        if not current_task or not isinstance(current_task, dict):
            return {}

        agent_id = current_task.get("assigned_agent_id")
        if not agent_id:
            return {}

        agent = self.registry.get(agent_id)
        if agent is None:
            observations = list(state.get("observations", []))
            observations.append(
                {
                    "missing_agent_id": agent_id,
                    "task_id": current_task.get("task_id"),
                    "reason": f"Agent instance '{agent_id}' not found in registry.",
                }
            )
            return {
                "current_task": None,
                "observations": observations,
            }

        workflow_id = state.get("workflow_id", "default_workflow")
        task_id = current_task.get("task_id", "task_1")
        iteration = state.get("iteration", 1)
        execution_id = f"exec_{task_id}_{iteration}"

        context_payload = state.get("context")
        if not isinstance(context_payload, ContextPackage):
            context_payload = ContextPackage()

        request = AgentRequest(
            workflow_id=workflow_id,
            task_id=task_id,
            execution_id=execution_id,
            agent_id=agent_id,
            objective=current_task.get("objective", ""),
            input=current_task.get("input", {}),
            context=context_payload,
            allowed_tools=agent.allowed_tools,
        )

        agent.validate_request(request)

        # Execute agent invocation asynchronously/synchronously
        response = _run_coroutine(agent.execute(request))

        # Validate agent response
        self.validator.validate(
            response,
            expected_agent_id=agent_id,
            expected_execution_id=execution_id,
        )

        # Record agent result and complete task
        agent_results = list(state.get("agent_results", []))
        agent_results.append(response)

        completed_tasks = list(state.get("completed_tasks", []))
        completed_tasks.append(current_task)

        return {
            "agent_results": agent_results,
            "completed_tasks": completed_tasks,
            "current_task": None,
            "status": WorkflowStatus.RUNNING,
        }
