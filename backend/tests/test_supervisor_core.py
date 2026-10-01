from __future__ import annotations

import pytest
from app.ai.agents.base_agent import BaseAgent
from app.ai.agents.contracts import (
    AgentDefinition,
    AgentRequest,
    AgentResponse,
    AgentStatus,
    ExecutionStatus,
)
from app.ai.orchestrator.dispatch import AgentDispatcher
from app.ai.orchestrator.planner import Planner
from app.ai.orchestrator.registry import AgentRegistry
from app.ai.orchestrator.router import AgentRouter
from app.ai.orchestrator.supervisor import create_supervisor_nodes
from app.ai.workflows.execution import WorkflowExecutionEngine
from app.ai.workflows.graph import create_workflow_graph
from app.ai.workflows.state import (
    WorkflowStatus,
    create_initial_workflow_state,
)


class MockResearchAgent(BaseAgent):
    """Concrete dummy BaseAgent implementation for Phase 3.3 tests."""

    def __init__(
        self,
        agent_id: str = "mock_researcher",
        status: AgentStatus = AgentStatus.AVAILABLE,
    ) -> None:
        definition = AgentDefinition(
            agent_id=agent_id,
            name="Mock Research Agent",
            version="1.0.0",
            capabilities=["literature_search", "web_search", "summarization", "synthesis", "academic_writing", "citation_validation", ], 
            supported_inputs=["text"],
            supported_outputs=["json"],
            allowed_tools=["search_tool"],
            status=status,
        )
        super().__init__(definition)

    async def execute(self, request: AgentRequest) -> AgentResponse:
        self.validate_request(request)
        return AgentResponse(
            execution_id=request.execution_id,
            agent_id=self.agent_id,
            status=ExecutionStatus.COMPLETED,
            result={"summary": f"Analyzed objective: {request.objective}"},
            evidence=["source_1"],
            sources=["http://example.com"],
            confidence=0.95,
        )


@pytest.fixture
def registry() -> AgentRegistry:
    reg = AgentRegistry()
    agent = MockResearchAgent()
    reg.register(agent)
    return reg


def test_planner_creates_initial_plan():
    planner = Planner()
    state = create_initial_workflow_state(
        workflow_id="wf_101",
        goal="Analyze Quantum Computing advancements",
        success_criteria=["Find key papers", "Summarize trends"],
    )

    update = planner.create_initial_plan(state)
    assert update["status"] == WorkflowStatus.RUNNING
    assert "current_plan" in update
    assert update["current_plan"]["goal"] == "Analyze Quantum Computing advancements"
    assert len(update["pending_tasks"]) >= 2
    assert update["pending_tasks"][0]["task_id"] == "task_1"
    assert update["pending_tasks"][0]["required_capabilities"] == ["literature_search"]
    assert update["pending_tasks"][1]["dependencies"] == ["task_1"]


def test_planner_idempotent_when_plan_exists():
    planner = Planner()
    state = create_initial_workflow_state(workflow_id="wf_101", goal="Test Goal")
    state["current_plan"] = {"tasks": []}
    state["status"] = WorkflowStatus.RUNNING

    update = planner.create_initial_plan(state)
    assert update == {}


def test_router_capability_matching_and_selection(registry: AgentRegistry):
    router = AgentRouter(registry=registry)
    state = create_initial_workflow_state(workflow_id="wf_101", goal="Test Goal")
    state["pending_tasks"] = [
        {
            "task_id": "task_1",
            "objective": "Search web",
            "required_capabilities": ["web_search"],
        }
    ]

    update = router.route_next_task(state)
    assert update["current_task"]["assigned_agent_id"] == "mock_researcher"
    assert len(update["pending_tasks"]) == 0


def test_router_unroutable_task_handling(registry: AgentRegistry):
    router = AgentRouter(registry=registry)
    state = create_initial_workflow_state(workflow_id="wf_101", goal="Test Goal")
    state["pending_tasks"] = [
        {
            "task_id": "task_unroutable",
            "objective": "Do Quantum Teleportation",
            "required_capabilities": ["quantum_teleportation"],
        }
    ]

    update = router.route_next_task(state)
    assert update["current_task"] is None
    assert len(update["observations"]) == 1
    assert update["observations"][0]["unroutable_task"]["task_id"] == "task_unroutable"


def test_agent_dispatcher(registry: AgentRegistry):
    dispatcher = AgentDispatcher(registry=registry)
    state = create_initial_workflow_state(workflow_id="wf_101", goal="Test Goal")
    state["current_task"] = {
        "task_id": "task_1",
        "assigned_agent_id": "mock_researcher",
        "objective": "Summarize papers",
        "input": {},
    }

    update = dispatcher.dispatch_task(state)
    assert update["current_task"] is None
    assert len(update["agent_results"]) == 1
    assert update["agent_results"][0].status == ExecutionStatus.COMPLETED
    assert len(update["completed_tasks"]) == 1
    assert update["completed_tasks"][0]["task_id"] == "task_1"


def test_supervisor_end_to_end_graph_execution(registry: AgentRegistry):
    supervisor_nodes = create_supervisor_nodes(registry=registry)
    graph = create_workflow_graph(custom_nodes=supervisor_nodes)

    engine = WorkflowExecutionEngine(max_iterations=5)
    initial_state = create_initial_workflow_state(
        workflow_id="wf_e2e",
        goal="Research AI Assistant Trends",
    )

    final_state = engine.run(initial_state, graph=graph)

    # Verify state updates from Planner -> Router -> Agent Execution
    assert len(final_state["agent_results"]) == 4
    assert all(
        result.agent_id == "mock_researcher"
        for result in final_state["agent_results"]
    )
    assert len(final_state["completed_tasks"]) == 4
    assert final_state["status"] == WorkflowStatus.COMPLETED
