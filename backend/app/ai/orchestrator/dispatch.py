from __future__ import annotations

import asyncio
import concurrent.futures
import logging
import time
from typing import TYPE_CHECKING, Any

from app.core.run_context import announce
from app.ai.agents.contracts import AgentRequest
from app.ai.evidence.ledger import build_ledger
from app.ai.orchestrator.registry import AgentRegistry
from app.ai.orchestrator.validator import OutputValidator
from app.core.run_context import run_cancellable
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
            future = executor.submit(asyncio.run, run_cancellable(coro))
            return future.result()
    else:
        return asyncio.run(run_cancellable(coro))


def latest_artifacts(agent_results: list[Any]) -> dict[str, dict[str, Any]]:
    """Each agent's most recent successful result, for the agents that follow."""
    found: dict[str, dict[str, Any]] = {}
    for response in agent_results:
        data = getattr(response, "result", None)
        if data and str(getattr(response, "status", "")).endswith("COMPLETED"):
            found[response.agent_id] = data
    return found


class AgentDispatcher:
    """Agent request dispatcher and response validator bridge per TDD §24 and §30."""

    def __init__(
        self,
        registry: AgentRegistry,
        validator: OutputValidator | None = None,
        context_manager: ProjectContextManager | None = None,
        max_retries: int = 1,
    ) -> None:
        self.registry = registry
        self.validator = validator or OutputValidator()
        self.context_manager = context_manager
        self.max_retries = max_retries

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
        task_input = current_task.get("input") or {}
        # the team works only from what its own agents recorded, so IDs stay stable
        team = bool(task_input.get("team"))
        if self.context_manager is not None and workspace_id and not team:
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

        ws_root = str(context_payload.metadata.get("workspace_root") or "").strip()
        if ws_root and not context_payload.metadata.get("workspace_tree"):
            try:
                from app.ai.tools.workspace_tools import build_workspace_tree_summary

                tree_summary = build_workspace_tree_summary(ws_root)
                if tree_summary:
                    context_payload.metadata["workspace_tree"] = tree_summary
            except Exception:
                pass

        context_payload.metadata["evidence"] = build_ledger(
            state.get("agent_results", []), [] if team else context_payload.documents
        )
        context_payload.metadata["artifacts"] = latest_artifacts(
            state.get("agent_results", [])
        )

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
        api_calls_count = int(state.get("api_calls_count", 0))
        total_tokens_used = int(state.get("total_tokens_used", 0))

        last_exc: Exception | None = None
        response: Any = None
        is_successful = False

        for attempt in range(self.max_retries + 1):
            try:
                if hasattr(agent, "validate_request"):
                    agent.validate_request(request)

                api_calls_count += 1
                announce(
                    str(current_task.get("objective", "")).split(" for: ")[0],
                    stream=agent_id == "writing_agent",
                )
                exec_res = agent.execute(request)
                if asyncio.iscoroutine(exec_res) or hasattr(exec_res, "__await__"):
                    response = _run_coroutine(exec_res)
                else:
                    response = exec_res

                validation = self.validator.validate(
                    response,
                    expected_agent_id=agent_id,
                    expected_execution_id=execution_id,
                )
                if not validation.is_valid:
                    raise ValueError("; ".join(validation.errors))
                is_successful = True
                break
            except Exception as exc:
                last_exc = exc
                if attempt < self.max_retries:
                    time.sleep(0.5 * (2**attempt))

        if not is_successful:
            from app.ai.agents.contracts import AgentResponse, ExecutionStatus

            response = AgentResponse(
                execution_id=execution_id,
                agent_id=agent_id,
                status=ExecutionStatus.FAILED,
                result={},
                error=str(last_exc),
            )
            observations.append(
                {
                    "agent_execution_failure": {
                        "agent_id": agent_id,
                        "task_id": task_id,
                        "error": str(last_exc),
                    }
                }
            )
        else:
            usage = getattr(response, "usage", None)
            if isinstance(usage, dict):
                total_tokens_used += int(usage.get("total_tokens") or 0)

        # Record agent result and complete task
        agent_results = list(state.get("agent_results", []))
        agent_results.append(response)

        completed_tasks = list(state.get("completed_tasks", []))
        task_record = dict(current_task)
        reported_failure = str(getattr(response, "status", "")).endswith("FAILED")
        task_record["status"] = (
            "COMPLETED" if is_successful and not reported_failure else "FAILED"
        )
        completed_tasks.append(task_record)

        result_state: dict[str, Any] = {
            "agent_results": agent_results,
            "completed_tasks": completed_tasks,
            "current_task": None,
            "observations": observations,
            "status": WorkflowStatus.RUNNING,
            "api_calls_count": api_calls_count,
            "total_tokens_used": total_tokens_used,
        }

        res_dict = getattr(response, "result", None)
        if is_successful and isinstance(res_dict, dict) and res_dict.get("needs_outline_approval"):
            result_state["status"] = WorkflowStatus.WAITING_FOR_USER
            result_state["awaiting_approval_reason"] = "Check the outline before writing starts."
            result_state["pending_approval"] = {
                "type": "outline",
                "outline": res_dict["outline"],
                "task_id": task_id,
            }

        if is_successful and isinstance(res_dict, dict) and res_dict.get("proposed_command"):
            cmd = str(res_dict["proposed_command"])
            cwd = str(res_dict.get("cwd") or ws_root or "")
            reason = str(res_dict.get("command_reason") or "Gather empirical results from workspace")
            result_state["status"] = WorkflowStatus.WAITING_FOR_USER
            result_state["awaiting_approval_reason"] = str(
                res_dict.get("approval_reason")
                or f"Permission requested to run `{cmd}` in `{cwd}`: {reason}"
            )
            result_state["pending_approval"] = {
                "type": "command_execution",
                "command": cmd,
                "cwd": cwd,
                "reason": reason,
                "task_id": task_id,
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
