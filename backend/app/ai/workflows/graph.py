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


# Structural default nodes delegating to orchestrator components (TDD §20.6)
def default_planner_node(
    state: WorkflowState, llm_service: Any | None = None
) -> dict[str, Any]:
    """Default planner node delegating to Planner per TDD §22."""
    from app.ai.orchestrator.planner import Planner

    return Planner(llm_service=llm_service).create_initial_plan(state)


def default_router_node(
    state: WorkflowState, registry: Any | None = None
) -> dict[str, Any]:
    """Default router node delegating to AgentRouter per TDD §23."""
    from app.ai.orchestrator.registry import get_default_agent_registry
    from app.ai.orchestrator.router import AgentRouter

    reg = registry if registry is not None else get_default_agent_registry()
    return AgentRouter(registry=reg).route_next_task(state)


def default_agent_execution_node(
    state: WorkflowState,
    registry: Any | None = None,
    context_manager: Any | None = None,
) -> dict[str, Any]:
    """Default agent execution node delegating to AgentDispatcher per TDD §24."""
    from app.ai.orchestrator.dispatch import AgentDispatcher
    from app.ai.orchestrator.registry import get_default_agent_registry

    reg = registry if registry is not None else get_default_agent_registry()
    return AgentDispatcher(
        registry=reg, context_manager=context_manager
    ).dispatch_task(state)


def default_evaluator_node(
    state: WorkflowState, llm_service: Any | None = None
) -> dict[str, Any]:
    """Default evaluator node delegating to Evaluator per TDD §33."""
    from app.ai.orchestrator.evaluator import Evaluator

    return Evaluator(llm_service=llm_service).evaluate(state)


def default_replanner_node(state: WorkflowState) -> dict[str, Any]:
    """Default replanner node delegating to Replanner per TDD §34."""
    from app.ai.orchestrator.replanner import Replanner

    return Replanner().replan(state)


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
        WorkflowStatus.PAUSED,
        WorkflowStatus.WAITING_FOR_USER,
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
    agent_registry: Any | None = None,
    context_manager: Any | None = None,
    llm_service: Any | None = None,
) -> Any:
    """Build and compile the LangGraph workflow execution graph per TDD §20.6
    and §36.5.
    """
    from app.ai.orchestrator.registry import get_default_agent_registry

    reg = agent_registry if agent_registry is not None else get_default_agent_registry()

    def planner_node_handler(state: WorkflowState) -> dict[str, Any]:
        return default_planner_node(state, llm_service=llm_service)

    def router_node_handler(state: WorkflowState) -> dict[str, Any]:
        return default_router_node(state, registry=reg)

    def agent_execution_node_handler(state: WorkflowState) -> dict[str, Any]:
        return default_agent_execution_node(
            state, registry=reg, context_manager=context_manager
        )

    def evaluator_node_handler(state: WorkflowState) -> dict[str, Any]:
        return default_evaluator_node(state, llm_service=llm_service)

    nodes = {
        PLANNER_NODE: planner_node_handler,
        ROUTER_NODE: router_node_handler,
        AGENT_EXECUTION_NODE: agent_execution_node_handler,
        EVALUATOR_NODE: evaluator_node_handler,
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
