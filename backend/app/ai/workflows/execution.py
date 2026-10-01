from __future__ import annotations

from typing import Any

from langgraph.errors import GraphRecursionError

from app.ai.workflows.checkpoints import WorkflowCheckpointer
from app.ai.workflows.graph import create_workflow_graph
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
    ) -> None:
        self.max_iterations = max_iterations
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
    ) -> WorkflowState:
        """Mechanically execute the workflow graph until termination or until

        the maximum iteration limit is reached per TDD §31.4 and §35.4.
        """
        active_graph = graph or create_workflow_graph()
        workflow_id = state.get("workflow_id", "default_workflow")

        # Initial checkpoint boundary before execution begins
        if self.checkpointer:
            self.checkpointer.save_checkpoint(workflow_id, state)

        current_state = dict(state)
        iteration = current_state.get("iteration", 0)

        while iteration < self.max_iterations:
            current_state["iteration"] = iteration + 1

            # Invoke one bounded workflow execution cycle through LangGraph.
            # The graph contains four nodes per normal execution cycle:
            # planner -> router -> agent_execution -> evaluator.
            recursion_limit = (self.max_iterations * 4) + 1

            try:
                output_state = active_graph.invoke(
                    current_state,
                    config={"recursion_limit": recursion_limit},
                )
                current_state.update(output_state)
            except GraphRecursionError:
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

            # Check if workflow reached a terminal status
            status = current_state.get("status")
            if status in (
                WorkflowStatus.COMPLETED,
                WorkflowStatus.FAILED,
                WorkflowStatus.CANCELLED,
            ):
                break

        # If iteration limit reached without terminal status, mark the workflow
        # as failed and record the execution limitation (TDD §35.4).
        if iteration >= self.max_iterations and current_state.get("status") not in (
            WorkflowStatus.COMPLETED,
            WorkflowStatus.FAILED,
            WorkflowStatus.CANCELLED,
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

        return WorkflowState(**current_state)  # type: ignore
