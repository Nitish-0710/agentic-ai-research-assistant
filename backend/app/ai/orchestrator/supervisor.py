from __future__ import annotations

from collections.abc import Callable
from typing import Any

from app.ai.orchestrator.dispatch import AgentDispatcher
from app.ai.orchestrator.evaluator import Evaluator
from app.ai.orchestrator.planner import Planner
from app.ai.orchestrator.registry import AgentRegistry
from app.ai.orchestrator.replanner import Replanner
from app.ai.orchestrator.router import AgentRouter
from app.ai.orchestrator.validator import OutputValidator
from app.ai.workflows.graph import (
    AGENT_EXECUTION_NODE,
    EVALUATOR_NODE,
    PLANNER_NODE,
    REPLANNER_NODE,
    ROUTER_NODE,
)
from app.ai.workflows.state import WorkflowState


class Supervisor:
    """Supervisor Core orchestrator driving initial planning, capability routing,

    agent request dispatch, evaluation, and adaptive replanning per TDD §20 and §28.
    """

    def __init__(
        self,
        registry: AgentRegistry,
        validator: OutputValidator | None = None,
    ) -> None:
        self.registry = registry
        self.planner = Planner()
        self.router = AgentRouter(registry=registry)
        self.dispatcher = AgentDispatcher(registry=registry, validator=validator)
        self.evaluator = Evaluator()
        self.replanner = Replanner()

    def planner_node(self, state: WorkflowState) -> dict[str, Any]:
        """LangGraph node handler for initial planning step per TDD §22 and §28."""
        return self.planner.create_initial_plan(state)

    def router_node(self, state: WorkflowState) -> dict[str, Any]:
        """LangGraph node handler for agent selection and routing per TDD §23 and §28."""
        return self.router.route_next_task(state)

    def agent_execution_node(self, state: WorkflowState) -> dict[str, Any]:
        """LangGraph node handler for agent dispatch and execution per TDD §24 and §28."""
        return self.dispatcher.dispatch_task(state)

    def evaluator_node(self, state: WorkflowState) -> dict[str, Any]:
        """LangGraph node handler for result evaluation and goal completion checking

        per TDD §33 and §38.
        """
        return self.evaluator.evaluate(state)

    def replanner_node(self, state: WorkflowState) -> dict[str, Any]:
        """LangGraph node handler for observation-driven replanning per TDD §34."""
        return self.replanner.replan(state)

    def get_node_handlers(self) -> dict[str, Callable[[WorkflowState], dict[str, Any]]]:
        """Return node handler mappings ready for create_workflow_graph(custom_nodes=...)."""
        return {
            PLANNER_NODE: self.planner_node,
            ROUTER_NODE: self.router_node,
            AGENT_EXECUTION_NODE: self.agent_execution_node,
            EVALUATOR_NODE: self.evaluator_node,
            REPLANNER_NODE: self.replanner_node,
        }


def create_supervisor_nodes(
    registry: AgentRegistry,
    validator: OutputValidator | None = None,
) -> dict[str, Callable[[WorkflowState], dict[str, Any]]]:
    """Helper function to create Supervisor node handlers for LangGraph integration

    per TDD §20.6 and §28.
    """
    supervisor = Supervisor(registry=registry, validator=validator)
    return supervisor.get_node_handlers()
