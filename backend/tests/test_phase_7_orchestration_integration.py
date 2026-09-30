from __future__ import annotations

import pytest

from app.ai.agents import (
    CitationAgent,
    ConferenceAgent,
    ExecutionStatus,
    JournalAgent,
    ReviewerAgent,
)
from app.ai.llm import MockLLMService
from app.ai.orchestrator import (
    AgentDispatcher,
    AgentRegistry,
    AgentRouter,
    Evaluator,
    Replanner,
    Supervisor,
    register_research_agents,
)
from app.ai.workflows.state import WorkflowState, WorkflowStatus
from app.platform.context_manager import ContextPackage


@pytest.fixture
def phase_7_orchestration_env():
    """Fixture initializing AgentRegistry with all research agents (including Phase 7 agents) and orchestration components."""
    llm_service = MockLLMService(
        default_response="Phase 7 Orchestration Response: Peer review evaluation and publication strategy ready."
    )
    registry = AgentRegistry()
    register_research_agents(registry=registry, llm_service=llm_service)

    router = AgentRouter(registry=registry)
    dispatcher = AgentDispatcher(registry=registry)
    evaluator = Evaluator()
    replanner = Replanner()
    supervisor = Supervisor(registry=registry)

    return {
        "llm_service": llm_service,
        "registry": registry,
        "router": router,
        "dispatcher": dispatcher,
        "evaluator": evaluator,
        "replanner": replanner,
        "supervisor": supervisor,
    }


def test_reviewer_agent_registry_registration(phase_7_orchestration_env):
    """Verify ReviewerAgent registration in AgentRegistry via register_research_agents()."""
    registry = phase_7_orchestration_env["registry"]

    agent = registry.get("reviewer_agent")
    assert agent is not None
    assert isinstance(agent, ReviewerAgent)

    definition = registry.get_definition("reviewer_agent")
    assert definition is not None
    assert definition.agent_id == "reviewer_agent"
    assert "reviewer_simulation" in definition.capabilities
    assert "peer_review" in definition.capabilities
    assert "manuscript_evaluation" in definition.capabilities


def test_phase_7_agents_candidate_discovery(phase_7_orchestration_env):
    """Verify all Phase 7 agents are discoverable through capability resolution in AgentRegistry."""
    registry = phase_7_orchestration_env["registry"]

    capability_test_cases = [
        (["citation_generation"], "citation_agent"),
        (["reference_formatting"], "citation_agent"),
        (["conference_recommendation"], "conference_agent"),
        (["venue_selection"], "conference_agent"),
        (["journal_recommendation"], "journal_agent"),
        (["reviewer_simulation"], "reviewer_agent"),
        (["peer_review"], "reviewer_agent"),
        (["manuscript_evaluation"], "reviewer_agent"),
    ]

    for req_caps, expected_agent_id in capability_test_cases:
        candidates = registry.find_candidates(req_caps)
        assert len(candidates) >= 1, f"No candidates found for capabilities: {req_caps}"
        assert any(
            c.agent_id == expected_agent_id for c in candidates
        ), f"Expected agent '{expected_agent_id}' not found among candidates: {[c.agent_id for c in candidates]}"


def test_routing_to_reviewer_agent(phase_7_orchestration_env):
    """Verify AgentRouter routes task requiring reviewer capabilities to ReviewerAgent."""
    router = phase_7_orchestration_env["router"]

    state: WorkflowState = {
        "workflow_id": "wf-p7-route",
        "status": WorkflowStatus.RUNNING,
        "pending_tasks": [
            {
                "task_id": "task_rev_route",
                "objective": "Evaluate manuscript for peer review",
                "required_capabilities": ["reviewer_simulation"],
                "input": {
                    "topic": "Multi-Agent System Evaluation",
                    "manuscript": "Draft manuscript text...",
                },
            }
        ],
        "current_task": None,
    }

    routed_state = router.route_next_task(state)

    assert routed_state["status"] == WorkflowStatus.RUNNING
    assert routed_state["current_task"] is not None
    assert routed_state["current_task"]["assigned_agent_id"] == "reviewer_agent"
    assert len(routed_state["pending_tasks"]) == 0


def test_dispatch_compatibility_using_dispatch_task(phase_7_orchestration_env):
    """Verify AgentDispatcher dispatches routed ReviewerAgent task using standard dispatch_task(state) API."""
    router = phase_7_orchestration_env["router"]
    dispatcher = phase_7_orchestration_env["dispatcher"]

    context = ContextPackage(
        workflow_results=[
            {
                "agent_id": "writing_agent",
                "result": {"written_text": "Section 1: Introduction to AI Agents."},
            }
        ]
    )

    state: WorkflowState = {
        "workflow_id": "wf-p7-dispatch",
        "iteration": 1,
        "status": WorkflowStatus.RUNNING,
        "context": context,
        "pending_tasks": [
            {
                "task_id": "task_dispatch_rev",
                "objective": "Review draft manuscript",
                "required_capabilities": ["peer_review"],
                "input": {
                    "topic": "AI Agents",
                    "abstract": "Abstract of AI agents paper.",
                },
            }
        ],
        "current_task": None,
        "completed_tasks": [],
        "agent_results": [],
    }

    state.update(router.route_next_task(state))
    assert state["current_task"]["assigned_agent_id"] == "reviewer_agent"

    dispatch_res = dispatcher.dispatch_task(state)
    state.update(dispatch_res)

    assert len(state["completed_tasks"]) == 1
    assert len(state["agent_results"]) == 1

    result_response = state["agent_results"][0]
    assert result_response.agent_id == "reviewer_agent"
    assert result_response.status == ExecutionStatus.COMPLETED
    assert "reviewer_comments" in result_response.result
    assert "quality_assessment" in result_response.result


def test_preservation_of_orchestration_flow_and_no_special_case(phase_7_orchestration_env):
    """Verify Supervisor nodes execute Phase 7 agents without special-case branching or hardcoded paths."""
    supervisor = phase_7_orchestration_env["supervisor"]

    state: WorkflowState = {
        "workflow_id": "wf-p7-flow",
        "iteration": 1,
        "status": WorkflowStatus.RUNNING,
        "pending_tasks": [
            {
                "task_id": "task_flow_citation",
                "objective": "Format references in IEEE style",
                "required_capabilities": ["citation_generation"],
                "input": {"style": "IEEE", "title": "Attention Is All You Need"},
            },
            {
                "task_id": "task_flow_reviewer",
                "objective": "Perform peer review simulation",
                "required_capabilities": ["reviewer_simulation"],
                "input": {"topic": "Transformer Architectures"},
            },
        ],
        "current_task": None,
        "completed_tasks": [],
        "agent_results": [],
        "evaluations": [],
    }

    # 1. Router node
    route_1 = supervisor.router_node(state)
    state.update(route_1)
    assert state["current_task"]["assigned_agent_id"] == "citation_agent"

    # 2. Agent Execution node
    exec_1 = supervisor.agent_execution_node(state)
    state.update(exec_1)
    assert len(state["agent_results"]) == 1
    assert state["agent_results"][0].agent_id == "citation_agent"

    # 3. Evaluator node
    eval_1 = supervisor.evaluator_node(state)
    state.update(eval_1)

    # 4. Route next task (ReviewerAgent)
    route_2 = supervisor.router_node(state)
    state.update(route_2)
    assert state["current_task"]["assigned_agent_id"] == "reviewer_agent"

    # 5. Execute ReviewerAgent task
    exec_2 = supervisor.agent_execution_node(state)
    state.update(exec_2)
    assert len(state["agent_results"]) == 2
    assert state["agent_results"][1].agent_id == "reviewer_agent"

    # 6. Evaluate complete workflow state
    eval_2 = supervisor.evaluator_node(state)
    state.update(eval_2)

    assert len(state["completed_tasks"]) == 2
    assert len(state["agent_results"]) == 2
    assert all(r.status == ExecutionStatus.COMPLETED for r in state["agent_results"])
