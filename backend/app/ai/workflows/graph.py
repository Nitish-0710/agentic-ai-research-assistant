from __future__ import annotations

from collections.abc import Callable
from typing import Any

from langgraph.graph import END, START, StateGraph

from app.ai.workflows.state import WorkflowState, WorkflowStatus

# Node identifier constants per TDD §20.6 and §31.2
PLANNER_NODE = "planner"
ROUTER_NODE = "router"
AGENT_EXECUTION_NODE = "agent_execution"
EVALUATOR_NODE = "evaluator"
REPLANNER_NODE = "replanner"


# Structural foundation placeholder nodes (TDD §20.6)
def default_planner_node(state: WorkflowState) -> dict[str, Any]:
    """Structural foundation placeholder for planner node."""
    status = state.get("status", WorkflowStatus.PENDING)
    new_status = WorkflowStatus.PLANNING if status == WorkflowStatus.PENDING else status
    return {"status": new_status}


def default_router_node(state: WorkflowState) -> dict[str, Any]:
    """Structural foundation placeholder for router / agent selector node."""
    return {"status": WorkflowStatus.RUNNING}


def default_agent_execution_node(state: WorkflowState) -> dict[str, Any]:
    """Structural foundation placeholder for agent execution node."""
    return {}


def default_evaluator_node(state: WorkflowState) -> dict[str, Any]:
    """Structural foundation placeholder for evaluator node."""
    # If no pending tasks remain and status is running, mark completed by default
    pending = state.get("pending_tasks", [])
    if not pending and state.get("status") == WorkflowStatus.RUNNING:
        return {"status": WorkflowStatus.COMPLETED}
    return {"status": WorkflowStatus.EVALUATING}


def default_replanner_node(state: WorkflowState) -> dict[str, Any]:
    """Structural foundation placeholder for replanner node."""
    return {"status": WorkflowStatus.REPLANNING}


def route_evaluation(state: WorkflowState) -> str:
    """Determine the next workflow transition from evaluation state per TDD §36.5.

    Returns:
        "complete" -> transition to END
        "replan"   -> transition to replanner node
        "continue" -> transition to router node
    """
    status = state.get("status")

    if status in (
        WorkflowStatus.COMPLETED,
        WorkflowStatus.FAILED,
        WorkflowStatus.CANCELLED,
    ):
        return "complete"

    evaluations = state.get("evaluations", [])
    latest_eval = evaluations[-1] if evaluations else {}

    if isinstance(latest_eval, dict):
        if latest_eval.get("goal_completed", False):
            return "complete"
        if latest_eval.get("requires_replanning", False):
            return "replan"

    if status == WorkflowStatus.REPLANNING:
        return "replan"

    return "continue"


def create_workflow_graph(
    custom_nodes: dict[str, Callable[[WorkflowState], dict[str, Any]]] | None = None,
    checkpointer: Any = None,
) -> Any:
    """Build and compile the LangGraph workflow execution graph per TDD §20.6
    and §36.5.
    """
    nodes = {
        PLANNER_NODE: default_planner_node,
        ROUTER_NODE: default_router_node,
        AGENT_EXECUTION_NODE: default_agent_execution_node,
        EVALUATOR_NODE: default_evaluator_node,
        REPLANNER_NODE: default_replanner_node,
    }

    if custom_nodes:
        nodes.update(custom_nodes)

    builder = StateGraph(WorkflowState)

    # Register workflow nodes
    for name, handler in nodes.items():
        builder.add_node(name, handler)

    # Establish linear workflow backbone edges (TDD §20.6)
    builder.add_edge(START, PLANNER_NODE)
    builder.add_edge(PLANNER_NODE, ROUTER_NODE)
    builder.add_edge(ROUTER_NODE, AGENT_EXECUTION_NODE)
    builder.add_edge(AGENT_EXECUTION_NODE, EVALUATOR_NODE)

    # Establish conditional routing from evaluator (TDD §36.2 & §36.5)
    builder.add_conditional_edges(
        EVALUATOR_NODE,
        route_evaluation,
        {
            "complete": END,
            "replan": REPLANNER_NODE,
            "continue": ROUTER_NODE,
        },
    )

    # Replan loops back to router for subsequent execution (TDD §34.2)
    builder.add_edge(REPLANNER_NODE, ROUTER_NODE)

    if checkpointer is not None:
        return builder.compile(checkpointer=checkpointer)

    return builder.compile()
