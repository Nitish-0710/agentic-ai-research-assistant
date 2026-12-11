from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

from langgraph.errors import GraphRecursionError

from app.ai.workflows.checkpoints import WorkflowCheckpointer
from app.ai.workflows.graph import create_workflow_graph
from app.core.run_context import (
    UsageMeter,
    WorkflowCancelled,
    cancel_check,
    usage_meter,
)
from app.ai.workflows.state import WorkflowState, WorkflowStatus


class WorkflowExecutionEngine:
    """Mechanical workflow execution infrastructure managing graph execution,

    iteration stepping, persistence integration, and boundary limits per TDD §19.1, §31.1, and §31.5.
    """

    def __init__(
        self,
        checkpointer: WorkflowCheckpointer | None = None,
        max_iterations: int = 10,
        persistence_service: Any | None = None,
        session: Any | None = None,
        max_execution_seconds: float = 1200.0,
        max_total_tokens: int = 100_000,
        max_api_calls: int = 50,
    ) -> None:
        self.max_iterations = max_iterations
        self.max_execution_seconds = max_execution_seconds
        self.max_total_tokens = max_total_tokens
        self.max_api_calls = max_api_calls
        if checkpointer is not None:
            self.checkpointer = checkpointer
            if persistence_service is not None and getattr(self.checkpointer, "persistence_service", None) is None:
                self.checkpointer.persistence_service = persistence_service
        elif persistence_service is not None or session is not None:
            self.checkpointer = WorkflowCheckpointer(
                persistence_service=persistence_service, session=session
            )
        else:
            self.checkpointer = None

    def restore_from_checkpoint(
        self, workflow_id: str, iteration: int | None = None
    ) -> WorkflowState | None:
        """Restore a workflow state from its latest valid persisted checkpoint per TDD §54.8."""
        if self.checkpointer is not None:
            return self.checkpointer.restore_state(workflow_id, iteration)
        return None

    def run(
        self,
        state: WorkflowState,
        graph: Any = None,
        should_pause: Callable[[], bool] | None = None,
        should_cancel: Callable[[], bool] | None = None,
        on_event: Callable[[str, dict[str, Any]], None] | None = None,
    ) -> WorkflowState:
        """Mechanically execute the workflow graph until termination or until

        the maximum iteration / budget / control limit is reached per TDD §31.4 and §35.4.
        """
        meter = UsageMeter()
        meter_token = usage_meter.set(meter)
        cancel_token = cancel_check.set(should_cancel)
        try:
            return self._run(
                state, meter, graph, should_pause, should_cancel, on_event
            )
        finally:
            usage_meter.reset(meter_token)
            cancel_check.reset(cancel_token)

    def _run(
        self,
        state: WorkflowState,
        meter: UsageMeter,
        graph: Any,
        should_pause: Callable[[], bool] | None,
        should_cancel: Callable[[], bool] | None,
        on_event: Callable[[str, dict[str, Any]], None] | None,
    ) -> WorkflowState:
        active_graph = graph or create_workflow_graph()
        workflow_id = state.get("workflow_id", "default_workflow")
        start_time = time.monotonic()

        def _emit(event_type: str, payload: dict[str, Any]) -> None:
            if on_event is not None:
                try:
                    on_event(event_type, payload)
                except Exception:
                    pass

        # Initial checkpoint boundary before execution begins
        if self.checkpointer:
            self.checkpointer.save_checkpoint(workflow_id, state)

        current_state = dict(state)
        iteration = current_state.get("iteration", 0)
        tokens_before_run = int(current_state.get("total_tokens_used", 0))
        _emit("workflow_started", {"workflow_id": workflow_id, "iteration": iteration})

        while iteration < self.max_iterations:
            if should_cancel is not None and should_cancel():
                current_state["status"] = WorkflowStatus.CANCELLED
                if self.checkpointer:
                    self.checkpointer.save_checkpoint(workflow_id, current_state)  # type: ignore
                _emit("workflow_cancelled", {"workflow_id": workflow_id, "iteration": iteration})
                break

            if should_pause is not None and should_pause():
                current_state["status"] = WorkflowStatus.PAUSED
                if self.checkpointer:
                    self.checkpointer.save_checkpoint(workflow_id, current_state)  # type: ignore
                _emit("workflow_paused", {"workflow_id": workflow_id, "iteration": iteration})
                break

            elapsed = time.monotonic() - start_time
            tokens_used = int(current_state.get("total_tokens_used", 0))
            api_calls = int(current_state.get("api_calls_count", 0))

            budget_msg: str | None = None
            if elapsed > self.max_execution_seconds:
                budget_msg = f"Execution time budget ({self.max_execution_seconds}s) exceeded."
            elif tokens_used > self.max_total_tokens:
                budget_msg = f"Token budget ({self.max_total_tokens}) exceeded ({tokens_used} tokens)."
            elif api_calls >= self.max_api_calls:
                budget_msg = f"API call budget ({self.max_api_calls}) exceeded ({api_calls} calls)."

            if budget_msg is not None:
                current_state["status"] = WorkflowStatus.FAILED
                current_state.setdefault("observations", [])
                if isinstance(current_state["observations"], list):
                    current_state["observations"].append({"budget_exceeded": budget_msg})
                if self.checkpointer:
                    self.checkpointer.save_checkpoint(workflow_id, current_state)  # type: ignore
                _emit("budget_exceeded", {"workflow_id": workflow_id, "reason": budget_msg})
                break

            current_state["iteration"] = iteration + 1

            # Invoke one bounded workflow execution cycle through LangGraph.
            # The graph contains four nodes per normal execution cycle:
            # planner -> router -> agent_execution -> evaluator.
            recursion_limit = (self.max_iterations * 4) + 1

            try:
                prev_results_count = len(current_state.get("agent_results", []))
                for step_state in active_graph.stream(
                    current_state,
                    config={"recursion_limit": recursion_limit},
                    stream_mode="values",
                ):
                    if isinstance(step_state, dict):
                        current_state.update(step_state)
                        current_state["total_tokens_used"] = max(
                            int(current_state.get("total_tokens_used", 0)),
                            tokens_before_run + meter.total_tokens,
                        )
                        new_results_count = len(current_state.get("agent_results", []))
                        if new_results_count > prev_results_count:
                            prev_results_count = new_results_count
                            if self.checkpointer:
                                self.checkpointer.save_checkpoint(
                                    workflow_id, current_state  # type: ignore
                                )
                            _emit(
                                "iteration_completed",
                                {
                                    "workflow_id": workflow_id,
                                    "iteration": current_state.get("iteration", 1),
                                    "status": str(current_state.get("status", "")),
                                    "completed_tasks": len(
                                        current_state.get("completed_tasks", [])
                                    ),
                                    "agent_results_count": new_results_count,
                                },
                            )
                            if (should_cancel is not None and should_cancel()) or (
                                should_pause is not None and should_pause()
                            ):
                                break
            except WorkflowCancelled:
                current_state["status"] = WorkflowStatus.CANCELLED
                current_state["current_task"] = None
                if self.checkpointer:
                    self.checkpointer.save_checkpoint(workflow_id, current_state)  # type: ignore
                _emit("workflow_cancelled", {"workflow_id": workflow_id, "iteration": iteration})
                break
            except GraphRecursionError:
                current_state["status"] = WorkflowStatus.RUNNING
                current_state["iteration"] = self.max_iterations
                iteration = self.max_iterations
                break
            except Exception as exc:
                if "observations" not in current_state or not isinstance(
                    current_state["observations"], list
                ):
                    current_state["observations"] = []
                current_state["observations"].append(
                    {
                        "workflow_execution_error": {
                            "iteration": current_state["iteration"],
                            "error": str(exc),
                        }
                    }
                )
                current_state["status"] = WorkflowStatus.FAILED
                if self.checkpointer:
                    try:
                        self.checkpointer.save_checkpoint(workflow_id, current_state)  # type: ignore
                    except Exception as chk_exc:
                        current_state["observations"].append(
                            {
                                "checkpoint_persistence_failure": {
                                    "iteration": current_state["iteration"],
                                    "error": str(chk_exc),
                                }
                            }
                        )
                break

            iteration = current_state["iteration"]

            # Save checkpoint at iteration boundary
            if self.checkpointer:
                self.checkpointer.save_checkpoint(workflow_id, current_state)  # type: ignore

            # Check if workflow reached a terminal or pause/HITL status
            status = current_state.get("status")
            _emit(
                "iteration_completed",
                {
                    "workflow_id": workflow_id,
                    "iteration": iteration,
                    "status": str(status),
                    "completed_tasks": len(current_state.get("completed_tasks", [])),
                    "agent_results_count": len(current_state.get("agent_results", [])),
                },
            )
            if status in (
                WorkflowStatus.COMPLETED,
                WorkflowStatus.FAILED,
                WorkflowStatus.CANCELLED,
                WorkflowStatus.PAUSED,
                WorkflowStatus.WAITING_FOR_USER,
            ):
                break

        # If iteration limit reached without terminal status, mark the workflow
        # as failed and record the execution limitation (TDD §35.4).
        if iteration >= self.max_iterations and current_state.get("status") not in (
            WorkflowStatus.COMPLETED,
            WorkflowStatus.FAILED,
            WorkflowStatus.CANCELLED,
            WorkflowStatus.PAUSED,
            WorkflowStatus.WAITING_FOR_USER,
        ):
            current_state["status"] = WorkflowStatus.FAILED
            if "observations" not in current_state or not isinstance(
                current_state["observations"], list
            ):
                current_state["observations"] = []
            current_state["observations"].append(
                {
                    "limitation": (
                        f"Maximum iteration limit ({self.max_iterations}) reached without goal completion."
                    )
                }
            )
            if self.checkpointer:
                self.checkpointer.save_checkpoint(workflow_id, current_state)  # type: ignore

        final_status = str(current_state.get("status", ""))
        _emit(
            "workflow_finished",
            {
                "workflow_id": workflow_id,
                "status": final_status,
                "iteration": current_state.get("iteration", iteration),
            },
        )

        return WorkflowState(**current_state)  # type: ignore
