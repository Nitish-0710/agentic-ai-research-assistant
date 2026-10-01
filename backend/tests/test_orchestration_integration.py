from __future__ import annotations

import pytest
from app.ai.agents import (
    ExecutionStatus,
    LiteratureReviewAgent,
    LiteratureSearchAgent,
    PaperAnalysisAgent,
    ResearchGapAgent,
)
from app.ai.llm import MockLLMService
from app.ai.orchestrator import (
    AgentDispatcher,
    AgentRegistry,
    AgentRouter,
    Evaluator,
    register_research_agents,
)
from app.ai.tools import (
    AcademicPaper,
    AcademicSearchTool,
    MockAcademicSearchProvider,
    ToolRegistry,
)
from app.ai.workflows.state import WorkflowState, WorkflowStatus
from app.platform.context_manager.contracts import ContextPackage


@pytest.fixture
def setup_orchestration_env():
    """Fixture providing initialized ToolRegistry, MockLLMService, and AgentRegistry with 4 research agents."""
    tool_provider = MockAcademicSearchProvider(
        papers=[
            AcademicPaper(
                paper_id="p-100",
                title="Deep Learning in Healthcare",
                abstract="Overview of AI medical applications.",
            )
        ]
    )
    tool_registry = ToolRegistry()
    tool_registry.register(AcademicSearchTool(provider=tool_provider))

    llm_service = MockLLMService(default_response="Orchestrated LLM Research Response.")

    agent_registry = AgentRegistry()
    register_research_agents(
        registry=agent_registry,
        llm_service=llm_service,
        tool_registry=tool_registry,
    )

    router = AgentRouter(registry=agent_registry)
    dispatcher = AgentDispatcher(registry=agent_registry)
    evaluator = Evaluator()

    return {
        "tool_registry": tool_registry,
        "llm_service": llm_service,
        "agent_registry": agent_registry,
        "router": router,
        "dispatcher": dispatcher,
        "evaluator": evaluator,
    }


# ============================================================================
# 1. Agent Registration & Resolution Tests
# ============================================================================


def test_research_agents_registration(setup_orchestration_env):
    """Verify all four Phase 5 research agents are registered in AgentRegistry."""
    registry = setup_orchestration_env["agent_registry"]

    agent_ids = [defn.agent_id for defn in registry.list_agents()]
    assert "literature_search_agent" in agent_ids
    assert "paper_analysis_agent" in agent_ids
    assert "literature_review_agent" in agent_ids
    assert "research_gap_agent" in agent_ids

    assert isinstance(registry.get("literature_search_agent"), LiteratureSearchAgent)
    assert isinstance(registry.get("paper_analysis_agent"), PaperAnalysisAgent)
    assert isinstance(registry.get("literature_review_agent"), LiteratureReviewAgent)
    assert isinstance(registry.get("research_gap_agent"), ResearchGapAgent)


def test_agent_resolution_by_capability(setup_orchestration_env):
    """Verify AgentRouter resolves tasks to correct specialized agent based on required capabilities."""
    router = setup_orchestration_env["router"]

    capabilities_map = [
        (["literature_search"], "literature_search_agent"),
        (["academic_search"], "literature_search_agent"),
        (["paper_analysis"], "paper_analysis_agent"),
        (["content_analysis"], "paper_analysis_agent"),
        (["literature_review"], "literature_review_agent"),
        (["synthesis"], "literature_review_agent"),
        (["research_gap_analysis"], "research_gap_agent"),
        (["gap_identification"], "research_gap_agent"),
    ]

    for req_caps, expected_agent_id in capabilities_map:
        state: WorkflowState = {
            "workflow_id": "wf-route",
            "status": WorkflowStatus.RUNNING,
            "pending_tasks": [
                {
                    "task_id": f"task_{expected_agent_id}",
                    "objective": "Test objective",
                    "required_capabilities": req_caps,
                    "input": {},
                }
            ],
            "current_task": None,
        }

        updated = router.route_next_task(state)
        assert updated["current_task"] is not None
        assert updated["current_task"]["assigned_agent_id"] == expected_agent_id


# ============================================================================
# 2. Agent Dispatch & Request/Response Propagation Tests
# ============================================================================


def test_dispatch_literature_search_agent(setup_orchestration_env):
    """Verify AgentDispatcher dispatches task to LiteratureSearchAgent via controlled tool layer."""
    router = setup_orchestration_env["router"]
    dispatcher = setup_orchestration_env["dispatcher"]

    state: WorkflowState = {
        "workflow_id": "wf-lit-search",
        "iteration": 1,
        "status": WorkflowStatus.RUNNING,
        "pending_tasks": [
            {
                "task_id": "task_lit_1",
                "objective": "Find papers on neural networks",
                "required_capabilities": ["literature_search"],
                "input": {"query": "neural networks", "limit": 5},
            }
        ],
        "current_task": None,
        "completed_tasks": [],
        "agent_results": [],
    }

    # 1. Route task
    route_update = router.route_next_task(state)
    state.update(route_update)
    assert state["current_task"]["assigned_agent_id"] == "literature_search_agent"

    # 2. Dispatch task
    dispatch_update = dispatcher.dispatch_task(state)
    state.update(dispatch_update)

    assert len(state["completed_tasks"]) == 1
    assert len(state["agent_results"]) == 1

    resp = state["agent_results"][0]
    assert resp.agent_id == "literature_search_agent"
    assert resp.status == ExecutionStatus.COMPLETED
    assert resp.result["query"] == "neural networks"
    assert len(resp.result["papers"]) == 1


def test_dispatch_paper_analysis_agent(setup_orchestration_env):
    """Verify AgentDispatcher dispatches task to PaperAnalysisAgent with ContextPackage."""
    router = setup_orchestration_env["router"]
    dispatcher = setup_orchestration_env["dispatcher"]

    context = ContextPackage(
        documents=[{"content": "Quantum advantage in 50-qubit processor."}],
        sources=[{"document_id": "doc-1"}],
    )

    state: WorkflowState = {
        "workflow_id": "wf-paper-analysis",
        "iteration": 1,
        "status": WorkflowStatus.RUNNING,
        "context": context,
        "pending_tasks": [
            {
                "task_id": "task_analysis_1",
                "objective": "Analyze quantum computing paper",
                "required_capabilities": ["paper_analysis"],
                "input": {},
            }
        ],
        "current_task": None,
        "completed_tasks": [],
        "agent_results": [],
    }

    route_update = router.route_next_task(state)
    state.update(route_update)
    assert state["current_task"]["assigned_agent_id"] == "paper_analysis_agent"

    dispatch_update = dispatcher.dispatch_task(state)
    state.update(dispatch_update)

    assert len(state["agent_results"]) == 1
    resp = state["agent_results"][0]
    assert resp.agent_id == "paper_analysis_agent"
    assert resp.status == ExecutionStatus.COMPLETED
    assert "Orchestrated LLM Research Response" in resp.result["analysis"]


def test_dispatch_literature_review_agent(setup_orchestration_env):
    """Verify AgentDispatcher dispatches task to LiteratureReviewAgent."""
    router = setup_orchestration_env["router"]
    dispatcher = setup_orchestration_env["dispatcher"]

    state: WorkflowState = {
        "workflow_id": "wf-review",
        "iteration": 1,
        "status": WorkflowStatus.RUNNING,
        "pending_tasks": [
            {
                "task_id": "task_review_1",
                "objective": "Synthesize literature review",
                "required_capabilities": ["literature_review"],
                "input": {"materials_text": "Paper 1: AI ethics. Paper 2: AI safety."},
            }
        ],
        "current_task": None,
        "completed_tasks": [],
        "agent_results": [],
    }

    route_update = router.route_next_task(state)
    state.update(route_update)
    assert state["current_task"]["assigned_agent_id"] == "literature_review_agent"

    dispatch_update = dispatcher.dispatch_task(state)
    state.update(dispatch_update)

    assert len(state["agent_results"]) == 1
    resp = state["agent_results"][0]
    assert resp.agent_id == "literature_review_agent"
    assert resp.status == ExecutionStatus.COMPLETED
    assert "Orchestrated LLM Research Response" in resp.result["review"]


def test_dispatch_research_gap_agent(setup_orchestration_env):
    """Verify AgentDispatcher dispatches task to ResearchGapAgent."""
    router = setup_orchestration_env["router"]
    dispatcher = setup_orchestration_env["dispatcher"]

    state: WorkflowState = {
        "workflow_id": "wf-gap",
        "iteration": 1,
        "status": WorkflowStatus.RUNNING,
        "pending_tasks": [
            {
                "task_id": "task_gap_1",
                "objective": "Identify research gaps in climate modeling",
                "required_capabilities": ["research_gap_analysis"],
                "input": {"literature_data": "Existing models lack fine-grained regional data."},
            }
        ],
        "current_task": None,
        "completed_tasks": [],
        "agent_results": [],
    }

    route_update = router.route_next_task(state)
    state.update(route_update)
    assert state["current_task"]["assigned_agent_id"] == "research_gap_agent"

    dispatch_update = dispatcher.dispatch_task(state)
    state.update(dispatch_update)

    assert len(state["agent_results"]) == 1
    resp = state["agent_results"][0]
    assert resp.agent_id == "research_gap_agent"
    assert resp.status == ExecutionStatus.COMPLETED
    assert "Orchestrated LLM Research Response" in resp.result["gap_analysis"]


# ============================================================================
# 3. Failure Propagation & Evaluation Compatibility Tests
# ============================================================================


def test_specialized_agent_failure_propagation(setup_orchestration_env):
    """Verify agent execution failures return structured FAILED AgentResponse recorded in state."""
    router = setup_orchestration_env["router"]
    dispatcher = setup_orchestration_env["dispatcher"]
    evaluator = setup_orchestration_env["evaluator"]

    # Dispatch PaperAnalysisAgent with no text or context (will fail gracefully)
    state: WorkflowState = {
        "workflow_id": "wf-fail",
        "iteration": 1,
        "status": WorkflowStatus.RUNNING,
        "pending_tasks": [
            {
                "task_id": "task_fail_1",
                "objective": "Analyze empty paper",
                "required_capabilities": ["paper_analysis"],
                "input": {},
            }
        ],
        "current_task": None,
        "completed_tasks": [],
        "agent_results": [],
        "evaluations": [],
    }

    state.update(router.route_next_task(state))
    state.update(dispatcher.dispatch_task(state))

    assert len(state["agent_results"]) == 1
    resp = state["agent_results"][0]
    assert resp.status == ExecutionStatus.FAILED
    assert "requires paper text or context" in resp.error

    # Evaluator processes the resulting workflow state.
    # A failed agent execution must not be treated as successful goal completion.
    eval_update = evaluator.evaluate(state)
    assert len(eval_update["evaluations"]) == 1
    assert eval_update["evaluations"][0]["goal_completed"] is False
    assert eval_update["evaluations"][0]["requires_replanning"] is True
