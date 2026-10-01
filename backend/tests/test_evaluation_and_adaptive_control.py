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
from app.ai.orchestrator.evaluator import Evaluator
from app.ai.orchestrator.registry import AgentRegistry
from app.ai.orchestrator.replanner import Replanner
from app.ai.orchestrator.supervisor import create_supervisor_nodes
from app.ai.workflows.execution import WorkflowExecutionEngine
from app.ai.workflows.graph import create_workflow_graph, route_evaluation
from app.ai.workflows.state import (
    WorkflowStatus,
    create_initial_workflow_state,
)


class MockAdaptiveAgent(BaseAgent):
    """Concrete mock BaseAgent for adaptive control tests."""

    def __init__(
        self,
        agent_id: str = "adaptive_agent",
        status: AgentStatus = AgentStatus.AVAILABLE,
    ) -> None:
        definition = AgentDefinition(
            agent_id=agent_id,
            name="Mock Adaptive Agent",
            version="1.0.0",
            capabilities=[
                "literature_search",
                "synthesis",
                "academic_writing",
                "citation_validation",
                "analysis",
            ],
            supported_inputs=["text"],
            supported_outputs=["json"],
            allowed_tools=[],
            status=status,
        )
        super().__init__(definition)

    async def execute(self, request: AgentRequest) -> AgentResponse:
        self.validate_request(request)
        return AgentResponse(
            execution_id=request.execution_id,
            agent_id=self.agent_id,
            status=ExecutionStatus.COMPLETED,
            result={"output": f"Result for {request.objective}: Find key papers"},
            evidence=["source_paper_1"],
            sources=["http://arxiv.org/1"],
            confidence=0.9,
        )


@pytest.fixture
def registry() -> AgentRegistry:
    reg = AgentRegistry()
    reg.register(MockAdaptiveAgent())
    return reg


def test_evaluator_goal_completion():
    evaluator = Evaluator()
    state = create_initial_workflow_state(
        workflow_id="wf_eval_1",
        goal="Research AI trends",
        success_criteria=["Find key papers"],
    )
    state["completed_tasks"] = [{"task_id": "task_1", "objective": "Find key papers"}]
    state["agent_results"] = [
        AgentResponse(
            execution_id="exec_1",
            agent_id="adaptive_agent",
            status=ExecutionStatus.COMPLETED,
            result={"summary": "Found Find key papers"},
        )
    ]

    update = evaluator.evaluate(state)
    assert update["status"] == WorkflowStatus.COMPLETED
    assert len(update["evaluations"]) == 1
    eval_rec = update["evaluations"][0]
    assert eval_rec["goal_completed"] is True
    assert eval_rec["requires_replanning"] is False


def test_evaluator_triggers_replanning_on_unroutable_observation():
    evaluator = Evaluator()
    state = create_initial_workflow_state(
        workflow_id="wf_eval_2",
        goal="Complex Research",
        success_criteria=["Goal A"],
    )
    state["observations"] = [
        {
            "unroutable_task": {"task_id": "task_unknown"},
            "reason": "No candidate available",
        }
    ]

    update = evaluator.evaluate(state)
    assert update["status"] == WorkflowStatus.REPLANNING
    assert update["evaluations"][0]["requires_replanning"] is True


def test_replanner_updates_plan_and_preserves_completed_work():
    replanner = Replanner()
    state = create_initial_workflow_state(workflow_id="wf_replan_1", goal="Goal")
    state["current_plan"] = {"version": 1, "tasks": []}
    state["evaluations"] = [
        {
            "goal_completed": False,
            "requires_replanning": True,
        }
    ]
    state["completed_tasks"] = [{"task_id": "task_1"}]
    state["agent_results"] = [{"result": "output"}]
    state["observations"] = [
        {
            "unroutable_task": {
                "task_id": "task_2",
                "objective": "Original",
                "required_capabilities": ["cap"],
            }
        }
    ]

    update = replanner.replan(state)
    assert update["status"] == WorkflowStatus.RUNNING
    assert update["current_plan"]["version"] == 2
    assert len(update["pending_tasks"]) == 1
    adapted_task = update["pending_tasks"][0]
    assert adapted_task["task_id"] == "task_2"
    assert adapted_task["required_capabilities"] == ["cap"]
    assert "Adapted: Original" in adapted_task["objective"]


def test_route_evaluation_logic():
    # Complete path
    state_complete = create_initial_workflow_state(workflow_id="w1", goal="g")
    state_complete["evaluations"] = [
        {"goal_completed": True, "requires_replanning": False}
    ]
    assert route_evaluation(state_complete) == "complete"

    # Replan path
    state_replan = create_initial_workflow_state(workflow_id="w2", goal="g")
    state_replan["evaluations"] = [
        {"goal_completed": False, "requires_replanning": True}
    ]
    assert route_evaluation(state_replan) == "replan"

    # Continue path
    state_continue = create_initial_workflow_state(workflow_id="w3", goal="g")
    state_continue["evaluations"] = [
        {"goal_completed": False, "requires_replanning": False}
    ]
    assert route_evaluation(state_continue) == "continue"


def test_adaptive_workflow_end_to_end(registry: AgentRegistry):
    supervisor_nodes = create_supervisor_nodes(registry=registry)
    graph = create_workflow_graph(custom_nodes=supervisor_nodes)
    engine = WorkflowExecutionEngine(max_iterations=10)

    initial_state = create_initial_workflow_state(
        workflow_id="wf_adaptive_e2e",
        goal="Analyze Quantum Algorithms",
        success_criteria=["Find key papers"],
    )

    final_state = engine.run(initial_state, graph=graph)
    assert final_state["status"] == WorkflowStatus.COMPLETED
    assert len(final_state["agent_results"]) >= 1
    assert len(final_state["evaluations"]) >= 1
    assert final_state["evaluations"][-1]["goal_completed"] is True


def test_evaluator_pending_tasks_prevent_premature_completion():
    """Verify that pending tasks keep the workflow in EVALUATING state and prevent premature goal completion."""
    evaluator = Evaluator()
    state = create_initial_workflow_state(
        workflow_id="wf_eval_pending",
        goal="Full Research Goal",
        success_criteria=["Find key papers", "Draft manuscript"],
    )
    state["completed_tasks"] = [{"task_id": "task_1", "objective": "Find key papers"}]
    state["pending_tasks"] = [{"task_id": "task_2", "objective": "Draft manuscript"}]
    state["agent_results"] = [
        AgentResponse(
            execution_id="exec_1",
            agent_id="adaptive_agent",
            status=ExecutionStatus.COMPLETED,
            result={"summary": "Found Find key papers"},
        )
    ]

    update = evaluator.evaluate(state)
    assert update["status"] == WorkflowStatus.EVALUATING
    eval_rec = update["evaluations"][0]
    assert eval_rec["goal_completed"] is False
    assert eval_rec["requires_replanning"] is False


def test_evaluator_unmet_criteria_triggers_replanning_when_no_pending_tasks():
    """Verify that if all tasks are processed but success criteria remain unmet, replanning is triggered."""
    evaluator = Evaluator()
    state = create_initial_workflow_state(
        workflow_id="wf_eval_unmet",
        goal="Full Research Goal",
        success_criteria=["Unmet Specific Criterion XYZ"],
    )
    state["completed_tasks"] = [{"task_id": "task_1", "objective": "Find key papers"}]
    state["pending_tasks"] = []
    state["agent_results"] = [
        AgentResponse(
            execution_id="exec_1",
            agent_id="adaptive_agent",
            status=ExecutionStatus.COMPLETED,
            result={"summary": "Found generic information"},
        )
    ]

    update = evaluator.evaluate(state)
    assert update["status"] == WorkflowStatus.REPLANNING
    eval_rec = update["evaluations"][0]
    assert eval_rec["goal_completed"] is False
    assert eval_rec["requires_replanning"] is True
    assert "Unmet Specific Criterion XYZ" in eval_rec["unmet_criteria"]

def test_evaluator_does_not_treat_completed_task_as_goal_evidence():
    """Verify that a completed task alone does not satisfy its matching criterion."""
    evaluator = Evaluator()
    state = create_initial_workflow_state(
        workflow_id="wf_eval_no_task_shortcut",
        goal="Research AI trends",
        success_criteria=["Find key papers"],
    )
    state["completed_tasks"] = [
        {"task_id": "task_1", "objective": "Find key papers"}
    ]
    state["pending_tasks"] = []
    state["agent_results"] = [
        AgentResponse(
            execution_id="exec_1",
            agent_id="adaptive_agent",
            status=ExecutionStatus.COMPLETED,
            result={"summary": "No relevant papers were found."},
        )
    ]

    update = evaluator.evaluate(state)
    eval_rec = update["evaluations"][0]

    assert update["status"] == WorkflowStatus.REPLANNING
    assert eval_rec["goal_completed"] is False
    assert eval_rec["requires_replanning"] is True
    assert "Find key papers" in eval_rec["unmet_criteria"]

def test_evaluator_record_structure():
    """Verify that the evaluation record contains all standard keys per Phase 9.3 requirements."""
    evaluator = Evaluator()
    state = create_initial_workflow_state(
        workflow_id="wf_eval_struct",
        goal="Structure check",
        success_criteria=["Criteria 1"],
    )
    update = evaluator.evaluate(state)
    eval_rec = update["evaluations"][0]
    assert "goal_completed" in eval_rec
    assert "requires_replanning" in eval_rec
    assert "completed_criteria" in eval_rec
    assert "unmet_criteria" in eval_rec
    assert "observations" in eval_rec
    assert "recommendations" in eval_rec

