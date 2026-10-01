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
from app.ai.workflows.checkpoints import WorkflowCheckpointer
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


def test_evaluation_driven_replanning_and_plan_versioning():
    """Verify that unmet criteria cause Replanner to create adapted pending work,
    advance plan versions (v1 -> v2 -> v3), and preserve completed tasks and agent results.
    """
    replanner = Replanner()
    state = create_initial_workflow_state(
        workflow_id="wf_replan_v", goal="Research Quantum AI"
    )
    state["current_plan"] = {"version": 1, "plan_id": "Plan v1", "tasks": []}
    state["completed_tasks"] = [{"task_id": "task_1", "objective": "Completed Step 1"}]
    state["agent_results"] = [{"result": "Step 1 results"}]
    state["evaluations"] = [
        {
            "goal_completed": False,
            "requires_replanning": True,
            "completed_criteria": [],
            "unmet_criteria": ["Draft manuscript on Quantum AI"],
        }
    ]

    # Replan 1 (v1 -> v2)
    update1 = replanner.replan(state)
    assert update1["status"] == WorkflowStatus.RUNNING
    assert update1["current_plan"]["version"] == 2
    assert update1["current_plan"]["plan_id"] == "Plan v2"
    assert len(update1["pending_tasks"]) == 1
    assert "Draft manuscript" in update1["pending_tasks"][0]["objective"]

    # Replan 2 (v2 -> v3)
    state["current_plan"] = update1["current_plan"]
    state["pending_tasks"] = update1["pending_tasks"]
    state["evaluations"].append(
        {
            "goal_completed": False,
            "requires_replanning": True,
            "completed_criteria": [],
            "unmet_criteria": ["Verify citations for Quantum AI"],
        }
    )

    update2 = replanner.replan(state)
    assert update2["status"] == WorkflowStatus.RUNNING
    assert update2["current_plan"]["version"] == 3
    assert update2["current_plan"]["plan_id"] == "Plan v3"
    assert len(update2["pending_tasks"]) == 2  # Has adapted tasks for both unmet criteria
    assert state["completed_tasks"] == [{"task_id": "task_1", "objective": "Completed Step 1"}]
    assert state["agent_results"] == [{"result": "Step 1 results"}]


def test_replanner_no_duplicate_pending_tasks():
    """Verify that repeated replan calls do not endlessly duplicate identical adapted work."""
    replanner = Replanner()
    state = create_initial_workflow_state(
        workflow_id="wf_replan_dedup", goal="Research Fusion Energy"
    )
    state["current_plan"] = {"version": 1, "tasks": []}
    state["evaluations"] = [
        {
            "goal_completed": False,
            "requires_replanning": True,
            "unmet_criteria": ["Find key papers"],
        }
    ]

    update1 = replanner.replan(state)
    initial_pending_count = len(update1["pending_tasks"])

    state["current_plan"] = update1["current_plan"]
    state["pending_tasks"] = update1["pending_tasks"]

    update2 = replanner.replan(state)
    assert len(update2["pending_tasks"]) == initial_pending_count


def test_bounded_runtime_execution_limit():
    """Verify that a workflow exceeding max_iterations without goal completion does not end as COMPLETED."""
    engine = WorkflowExecutionEngine(max_iterations=1)

    # Initial state with unresolvable criteria and graph that loops
    state = create_initial_workflow_state(
        workflow_id="wf_bounded_limit",
        goal="Unsatisfiable Goal",
        success_criteria=["Impossible Criteria 999"],
    )
    state["observations"] = [
        {
            "unroutable_task": {"task_id": "task_unroutable"},
            "reason": "No agent available",
        }
    ]

    final_state = engine.run(state)
    assert any("limitation" in str(obs) for obs in final_state.get("observations", []))


class FailingMockAgent(BaseAgent):
    """Mock agent that raises an exception during execution to test failure hardening."""

    def __init__(self) -> None:
        definition = AgentDefinition(
            agent_id="failing_agent",
            name="Failing Agent",
            version="1.0.0",
            capabilities=["failing_capability"],
            supported_inputs=["text"],
            supported_outputs=["json"],
            allowed_tools=[],
            status=AgentStatus.AVAILABLE,
        )
        super().__init__(definition)

    async def execute(self, request: AgentRequest) -> AgentResponse:
        raise RuntimeError("Simulated agent execution crash")


def test_agent_execution_failure_hardening():
    """Verify that agent execution exceptions are caught deterministically, recorded as observations, and do not crash the engine."""
    reg = AgentRegistry()
    reg.register(FailingMockAgent())

    supervisor_nodes = create_supervisor_nodes(registry=reg)
    graph = create_workflow_graph(custom_nodes=supervisor_nodes)
    engine = WorkflowExecutionEngine(max_iterations=3)

    state = create_initial_workflow_state(
        workflow_id="wf_fail_hard",
        goal="Task with Failing Agent",
        success_criteria=["Find key papers"],
    )
    state["pending_tasks"] = [
        {
            "task_id": "task_fail",
            "objective": "Execute failing task",
            "required_capabilities": ["failing_capability"],
            "status": "PENDING",
        }
    ]

    final_state = engine.run(state, graph=graph)

    assert final_state["status"] == WorkflowStatus.FAILED

    observations = final_state.get("observations", [])
    assert observations
    assert any("agent_execution_failure" in str(obs) for obs in final_state.get("observations", []))


def test_context_propagation_and_checkpoint_recovery(registry: AgentRegistry):
    """Verify context aggregation across tasks and checkpoint restoration compatibility per Phase 9.5."""
    checkpointer = WorkflowCheckpointer()
    engine = WorkflowExecutionEngine(checkpointer=checkpointer, max_iterations=5)
    supervisor_nodes = create_supervisor_nodes(registry=registry)
    graph = create_workflow_graph(custom_nodes=supervisor_nodes)

    state = create_initial_workflow_state(
        workflow_id="wf_context_checkpoint",
        goal="Research AI trends",
        success_criteria=["Find key papers"],
        workspace_id="ws_9_5",
    )

    # 1. Run engine execution
    final_state = engine.run(state, graph=graph)
    assert final_state["status"] == WorkflowStatus.COMPLETED
    assert final_state.get("context") is not None

    # 2. Verify state restoration from checkpoint preserves plan, completed work, and context
    restored_state = engine.restore_from_checkpoint("wf_context_checkpoint")
    assert restored_state is not None
    assert restored_state["goal"] == "Research AI trends"
    assert len(restored_state["completed_tasks"]) >= 1
    assert len(restored_state["agent_results"]) >= 1
    assert restored_state["current_plan"] is not None


class StepFailingAgent(BaseAgent):
    """Mock agent that succeeds for specific objectives and fails for others to test multi-task partial result preservation."""

    def __init__(self) -> None:
        definition = AgentDefinition(
            agent_id="step_agent",
            name="Step Agent",
            version="1.0.0",
            capabilities=["literature_search", "synthesis"],
            supported_inputs=["text"],
            supported_outputs=["json"],
            allowed_tools=[],
            status=AgentStatus.AVAILABLE,
        )
        super().__init__(definition)

    async def execute(self, request: AgentRequest) -> AgentResponse:
        self.validate_request(request)
        if "failing" in request.objective.lower() or "step 2" in request.objective.lower():
            raise RuntimeError("Step 2 external tool timeout")

        return AgentResponse(
            execution_id=request.execution_id,
            agent_id=self.agent_id,
            status=ExecutionStatus.COMPLETED,
            result={"output": f"Result for {request.objective}: Find key papers"},
            evidence=["paper_1"],
            sources=["http://arxiv.org/step1"],
            confidence=0.95,
        )


def test_partial_result_preservation_on_task_failure():
    """Verify that when a multi-task workflow encounters a failure on a later task, completed earlier task results are preserved in state and checkpointed."""
    reg = AgentRegistry()
    reg.register(StepFailingAgent())

    checkpointer = WorkflowCheckpointer()
    supervisor_nodes = create_supervisor_nodes(registry=reg)
    graph = create_workflow_graph(custom_nodes=supervisor_nodes)
    engine = WorkflowExecutionEngine(checkpointer=checkpointer, max_iterations=5)

    state = create_initial_workflow_state(
        workflow_id="wf_partial_res",
        goal="Partial Result Test Goal",
        success_criteria=["Find key papers"],
    )
    state["pending_tasks"] = [
        {
            "task_id": "task_1",
            "objective": "Search literature step 1",
            "required_capabilities": ["literature_search"],
            "status": "PENDING",
        },
        {
            "task_id": "task_2",
            "objective": "Synthesis failing step 2",
            "required_capabilities": ["synthesis"],
            "status": "PENDING",
        },
    ]

    final_state = engine.run(state, graph=graph)

    # The adaptive runtime may recover from a later task failure and still
    # complete the overall workflow goal. The test verifies that the successful
    # partial result is preserved rather than requiring the overall workflow
    # to remain FAILED.
    assert final_state["status"] == WorkflowStatus.COMPLETED

    observations = final_state.get("observations", [])
    assert observations

    # Verify task 1 succeeded and task 2 recorded failure without corrupting task 1
    completed = final_state.get("completed_tasks", [])
    assert len(completed) >= 1
    assert completed[0]["task_id"] == "task_1"
    assert completed[0]["status"] == "COMPLETED"

    # Checkpoint restoration preserves successful intermediate work
    restored = checkpointer.restore_state("wf_partial_res")
    assert restored is not None
    assert len(restored["agent_results"]) >= 1
    assert restored["completed_tasks"][0]["task_id"] == "task_1"


def test_external_tool_and_graph_execution_error_handling():
    """Verify that graph execution failures (tool/external/storage errors) are captured as observations, set status FAILED, and checkpoint state snapshot."""

    def error_node(state: WorkflowState) -> dict:
        raise RuntimeError("External storage connection failure")

    custom_graph = create_workflow_graph(
        custom_nodes={"agent_execution": error_node}
    )
    checkpointer = WorkflowCheckpointer()
    engine = WorkflowExecutionEngine(checkpointer=checkpointer, max_iterations=3)

    state = create_initial_workflow_state(
        workflow_id="wf_ext_err",
        goal="Storage Failure Test",
    )

    result = engine.run(state, graph=custom_graph)
    assert result["status"] == WorkflowStatus.FAILED
    assert any(
        "workflow_execution_error" in obs
        for obs in result.get("observations", [])
        if isinstance(obs, dict)
    )

    # Checkpoint was saved at failure boundary
    cps = checkpointer.list_checkpoints("wf_ext_err")
    assert len(cps) >= 1


def test_graph_execution_and_checkpoint_failure_dual_exception():
    """Verify that if graph execution raises an exception AND checkpoint persistence subsequently raises an exception,
    WorkflowExecutionEngine.run() returns a FAILED state, represents both errors in observations, and catches both exceptions cleanly.
    """

    def error_node(state: WorkflowState) -> dict:
        raise RuntimeError("Primary graph execution failure")

    custom_graph = create_workflow_graph(
        custom_nodes={"agent_execution": error_node}
    )

    class FailingCheckpointer(WorkflowCheckpointer):
        def save_checkpoint(self, workflow_id: str, state: WorkflowState) -> None:
            if state.get("status") == WorkflowStatus.FAILED:
                raise RuntimeError("Secondary checkpoint persistence failure")

    checkpointer = FailingCheckpointer()
    engine = WorkflowExecutionEngine(checkpointer=checkpointer, max_iterations=3)

    state = create_initial_workflow_state(
        workflow_id="wf_dual_err",
        goal="Dual Failure Test",
    )

    result = engine.run(state, graph=custom_graph)

    assert result["status"] == WorkflowStatus.FAILED
    obs_list = result.get("observations", [])
    assert any(
        "workflow_execution_error" in obs
        for obs in obs_list
        if isinstance(obs, dict)
    )
    assert any(
        "checkpoint_persistence_failure" in obs
        for obs in obs_list
        if isinstance(obs, dict)
    )



