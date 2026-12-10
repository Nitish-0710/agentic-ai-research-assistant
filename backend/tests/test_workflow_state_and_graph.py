from __future__ import annotations

from app.ai.agents.contracts import AgentResponse, ExecutionStatus
from app.ai.orchestrator.validator import OutputValidator
from app.ai.workflows.checkpoints import WorkflowCheckpointer
from app.ai.workflows.execution import WorkflowExecutionEngine
from app.ai.workflows.graph import (
    EVALUATOR_NODE,
    create_workflow_graph,
    route_evaluation,
)
from app.ai.workflows.state import (
    WorkflowState,
    WorkflowStatus,
    create_initial_workflow_state,
)


def test_workflow_status_enum_values():
    """Verify WorkflowStatus contains all required statuses per TDD §54.3."""
    expected = {
        "PENDING",
        "PLANNING",
        "RUNNING",
        "EVALUATING",
        "REPLANNING",
        "PAUSED",
        "WAITING_FOR_USER",
        "COMPLETED",
        "CANCELLED",
        "FAILED",
    }
    actual = {s.value for s in WorkflowStatus}
    assert actual == expected


def test_workflow_state_initialization():
    """Verify initial WorkflowState fields and defaults per TDD §3.6 and §31.3."""
    state = create_initial_workflow_state(
        workflow_id="wf-123",
        goal="Survey federated learning papers",
        success_criteria=["Find 10 papers", "Compare architectures"],
    )

    assert state["workflow_id"] == "wf-123"
    assert state["goal"] == "Survey federated learning papers"
    assert state["success_criteria"] == [
        "Find 10 papers",
        "Compare architectures",
    ]
    assert state["current_plan"] is None
    assert state["pending_tasks"] == []
    assert state["completed_tasks"] == []
    assert state["current_task"] is None
    assert state["agent_results"] == []
    assert state["observations"] == []
    assert state["evaluations"] == []
    assert state["iteration"] == 0
    assert state["status"] == WorkflowStatus.PENDING


def test_workflow_checkpoint_capture_and_restore():
    """Verify WorkflowCheckpointer snapshot isolation, listing, and recovery

    per TDD §3.11, §31.6, and §54.8.
    """
    checkpointer = WorkflowCheckpointer()
    state = create_initial_workflow_state(workflow_id="wf-456", goal="Initial Goal")

    # Capture initial checkpoint
    cp1 = checkpointer.save_checkpoint("wf-456", state)
    assert cp1.workflow_id == "wf-456"
    assert cp1.iteration == 0
    assert cp1.status == WorkflowStatus.PENDING.value

    # Mutate current state to ensure snapshot isolation
    state["iteration"] = 1
    state["status"] = WorkflowStatus.RUNNING
    state["pending_tasks"].append("Task 1")

    # Save second checkpoint
    cp2 = checkpointer.save_checkpoint("wf-456", state)
    assert cp2.iteration == 1
    assert cp2.status == WorkflowStatus.RUNNING.value

    # Verify original cp1 snapshot is unchanged
    assert cp1.state_snapshot["iteration"] == 0
    assert cp1.state_snapshot["pending_tasks"] == []

    # Verify retrieval
    assert checkpointer.get_checkpoint("wf-456", iteration=0) == cp1
    assert checkpointer.get_checkpoint("wf-456", iteration=1) == cp2
    assert checkpointer.get_checkpoint("wf-456") == cp2  # latest

    # Verify listing
    history = checkpointer.list_checkpoints("wf-456")
    assert len(history) == 2
    assert history[0].iteration == 0
    assert history[1].iteration == 1

    # Verify restoration
    restored = checkpointer.restore_state("wf-456", iteration=0)
    assert restored is not None
    assert restored["iteration"] == 0
    assert restored["status"] == WorkflowStatus.PENDING


def test_conditional_routing_logic():
    """Verify route_evaluation conditional transitions per TDD §36.5."""
    # Terminal statuses map to "complete"
    assert route_evaluation({"status": WorkflowStatus.COMPLETED}) == "complete"
    assert route_evaluation({"status": WorkflowStatus.FAILED}) == "complete"
    assert route_evaluation({"status": WorkflowStatus.CANCELLED}) == "complete"

    # Evaluation goal_completed maps to "complete"
    assert route_evaluation({"evaluations": [{"goal_completed": True}]}) == "complete"

    # Evaluation requires_replanning maps to "replan"
    assert (
        route_evaluation({"evaluations": [{"requires_replanning": True}]}) == "replan"
    )

    # Status REPLANNING maps to "replan"
    assert route_evaluation({"status": WorkflowStatus.REPLANNING}) == "replan"

    # Default running state continues to router
    assert (
        route_evaluation({"status": WorkflowStatus.RUNNING, "evaluations": []})
        == "continue"
    )


def test_workflow_graph_compilation_and_execution():
    """Verify LangGraph workflow graph construction and bounded execution."""

    graph = create_workflow_graph()
    assert graph is not None

    engine = WorkflowExecutionEngine(max_iterations=3)

    initial_state = create_initial_workflow_state(
        workflow_id="wf-test-graph",
        goal="Test Graph Compilation",
    )

    # Execute the adaptive graph through the bounded workflow runtime.
    final_state = engine.run(initial_state, graph=graph)

    # An incomplete goal must not be reported as successful completion.
    assert final_state["status"] != WorkflowStatus.COMPLETED
    assert final_state["iteration"] <= 3


def test_workflow_execution_engine_mechanical_run():
    """Verify mechanical execution loop and checkpoint integration per TDD §31.1

    and §31.4.
    """
    checkpointer = WorkflowCheckpointer()
    engine = WorkflowExecutionEngine(checkpointer=checkpointer, max_iterations=5)

    state = create_initial_workflow_state(
        workflow_id="wf-engine-test",
        goal="Engine Mechanical Test",
    )

    result_state = engine.run(state)

    assert result_state["status"] in {
        WorkflowStatus.COMPLETED,
        WorkflowStatus.FAILED,
        WorkflowStatus.CANCELLED,
    }
    assert result_state["iteration"] >= 1

    # Checkpoints captured before and during execution
    checkpoints = checkpointer.list_checkpoints("wf-engine-test")
    assert len(checkpoints) >= 2


def test_workflow_execution_engine_max_iterations_limit():
    """Verify enforcement of bounded iteration limits per TDD §31.5 and §35.4."""

    # Create custom nodes that simulate an indefinite looping evaluation
    def infinite_loop_evaluator(s: WorkflowState) -> dict:
        return {"status": WorkflowStatus.RUNNING}

    custom_graph = create_workflow_graph(
        custom_nodes={EVALUATOR_NODE: infinite_loop_evaluator}
    )

    checkpointer = WorkflowCheckpointer()
    engine = WorkflowExecutionEngine(checkpointer=checkpointer, max_iterations=3)

    state = create_initial_workflow_state(
        workflow_id="wf-limit-test",
        goal="Test Bounded Iterations",
    )

    result = engine.run(state, graph=custom_graph)

    # Loop terminates cleanly at max_iterations with FAILED status and limitation record
    assert result["iteration"] == 3
    assert result["status"] == WorkflowStatus.FAILED
    assert any(
        "Maximum iteration limit (3) reached without goal completion."
        in obs.get("limitation", "")
        for obs in result.get("observations", [])
    )


def test_integration_with_phase_3_1_contracts():
    """Verify integration of validated AgentResponse into WorkflowState per TDD

    §29.1 and §30.7.
    """
    state = create_initial_workflow_state(
        workflow_id="wf-contract-test",
        goal="Test 3.1 Integration",
    )

    response = AgentResponse(
        execution_id="exec-999",
        agent_id="search-agent",
        status=ExecutionStatus.COMPLETED,
        result={"papers_found": 3},
        evidence=["finding1"],
        sources=["doi:10.1000/182"],
        confidence=0.92,
    )

    # Validate output per TDD §29.1 before entering workflow state
    validator = OutputValidator()
    val_result = validator.validate(
        response,
        expected_agent_id="search-agent",
        expected_execution_id="exec-999",
    )
    assert val_result.is_valid is True

    # Append to agent_results
    state["agent_results"].append(response)
    assert len(state["agent_results"]) == 1
    assert state["agent_results"][0].result["papers_found"] == 3
    assert state["agent_results"][0].confidence == 0.92
