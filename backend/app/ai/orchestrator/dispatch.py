from __future__ import annotations

import asyncio
import concurrent.futures
import logging
from typing import TYPE_CHECKING, Any

from app.ai.agents.contracts import AgentRequest
from app.ai.orchestrator.registry import AgentRegistry
from app.ai.orchestrator.validator import OutputValidator
from app.ai.workflows.state import WorkflowState, WorkflowStatus
from app.platform.context_manager.contracts import ContextPackage, ContextRequest

if TYPE_CHECKING:
    from app.platform.context_manager.manager import ProjectContextManager

logger = logging.getLogger(__name__)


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
        context_manager: ProjectContextManager | None = None,
    ) -> None:
        self.registry = registry
        self.validator = validator or OutputValidator()
        self.context_manager = context_manager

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
        task_id = str(
            current_task.get("task_id")
            or current_task.get("id")
            or current_task.get("task_ref")
            or "task_1"
        )
        iteration = state.get("iteration", 1)
        execution_id = f"exec_{task_id}_{iteration}"

        context_payload = state.get("context")
        if not isinstance(context_payload, ContextPackage):
            context_payload = ContextPackage()

        workspace_id = state.get("workspace_id")
        if self.context_manager is not None and workspace_id:
            try:
                query_text = current_task.get("objective") or state.get("goal", "")
                rag_package = _run_coroutine(
                    self.context_manager.get_context(
                        ContextRequest(
                            workspace_id=str(workspace_id),
                            query=str(query_text),
                            task_id=task_id,
                        )
                    )
                )
                if isinstance(rag_package, ContextPackage):
                    merged_docs = list(rag_package.documents) + [
                        d for d in context_payload.documents if d not in rag_package.documents
                    ]
                    merged_memories = list(rag_package.memories) + [
                        m for m in context_payload.memories if m not in rag_package.memories
                    ]
                    merged_sources = list(rag_package.sources) + [
                        s for s in context_payload.sources if s not in rag_package.sources
                    ]
                    context_payload = ContextPackage(
                        documents=merged_docs,
                        memories=merged_memories,
                        conversation=list(rag_package.conversation)
                        or list(context_payload.conversation),
                        workflow_results=list(context_payload.workflow_results),
                        sources=merged_sources,
                        metadata={**rag_package.metadata, **context_payload.metadata},
                    )
            except Exception as exc:
                logger.warning(
                    "ContextManager retrieval failed for task '%s': %s", task_id, exc
                )

        allowed_tools = getattr(agent, "allowed_tools", None)
        if allowed_tools is None and hasattr(agent, "definition"):
            allowed_tools = getattr(agent.definition, "allowed_tools", [])

        request = AgentRequest(
            workflow_id=workflow_id,
            task_id=task_id,
            execution_id=execution_id,
            agent_id=agent_id,
            objective=current_task.get("objective", ""),
            input=current_task.get("input", {}),
            context=context_payload,
            allowed_tools=list(allowed_tools or []),
        )

        observations = list(state.get("observations", []))

        try:
            if hasattr(agent, "validate_request"):
                agent.validate_request(request)

            # Execute agent invocation asynchronously or synchronously
            exec_res = agent.execute(request)
            if asyncio.iscoroutine(exec_res) or hasattr(exec_res, "__await__"):
                response = _run_coroutine(exec_res)
            else:
                response = exec_res

            # Validate agent response
            self.validator.validate(
                response,
                expected_agent_id=agent_id,
                expected_execution_id=execution_id,
            )
            is_successful = True
        except Exception as exc:
            from app.ai.agents.contracts import AgentResponse, ExecutionStatus

            response = AgentResponse(
                execution_id=execution_id,
                agent_id=agent_id,
                status=ExecutionStatus.FAILED,
                result={},
                error=str(exc),
            )
            observations.append(
                {
                    "agent_execution_failure": {
                        "agent_id": agent_id,
                        "task_id": task_id,
                        "error": str(exc),
                    }
                }
            )
            is_successful = False

        # Record agent result and complete task
        agent_results = list(state.get("agent_results", []))
        agent_results.append(response)

        completed_tasks = list(state.get("completed_tasks", []))
        task_record = dict(current_task)
        task_record["status"] = "COMPLETED" if is_successful else "FAILED"
        completed_tasks.append(task_record)

        result_state: dict[str, Any] = {
            "agent_results": agent_results,
            "completed_tasks": completed_tasks,
            "current_task": None,
            "observations": observations,
            "status": WorkflowStatus.RUNNING,
        }

        # Aggregate updated research context into state context if workspace_id is set
        if state.get("workspace_id"):
            from app.ai.workflows.context_adapter import (
                update_workflow_research_context,
            )

            temp_state = dict(state)
            temp_state.update(result_state)
            try:
                updated_state = update_workflow_research_context(temp_state)
                result_state["context"] = updated_state.get("context")
            except Exception as exc:
                observations.append(
                    {
                        "context_update_failure": {
                            "task_id": task_id,
                            "error": str(exc),
                        }
                    }
                )

        return result_state
