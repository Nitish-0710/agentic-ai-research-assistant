from __future__ import annotations

import asyncio

import pytest
from app.ai.agents import (
    AgentRequest,
    AgentResponse,
    ExecutionStatus,
    OutlineAgent,
)
from app.ai.llm import MockLLMService
from app.ai.orchestrator import (
    AgentDispatcher,
    AgentRegistry,
    AgentRouter,
    register_research_agents,
)
from app.ai.workflows import transform_agent_responses_to_context_package
from app.ai.workflows.state import WorkflowState, WorkflowStatus
from app.platform.context_manager import ContextPackage, ContextRequest


# ============================================================================
# 1. OutlineAgent Contract & Execution Tests
# ============================================================================


def test_outline_agent_initialization():
    """Verify OutlineAgent default definition, ID, capabilities, and allowed_tools."""
    agent = OutlineAgent()
    assert agent.agent_id == "outline_agent"
    assert agent.name == "Outline Generation Agent"
    assert "outline_generation" in agent.capabilities
    assert "paper_structuring" in agent.capabilities
    assert agent.allowed_tools == []


def test_outline_agent_valid_execution():
    """Verify OutlineAgent generates structured outline using MockLLMService."""
    llm = MockLLMService(default_response="1. Title\n2. Abstract\n3. Introduction\n4. Related Work")
    agent = OutlineAgent(llm_service=llm)

    req = AgentRequest(
        workflow_id="wf-outline-1",
        task_id="task-outline-1",
        execution_id="exec-outline-1",
        agent_id="outline_agent",
        objective="Create paper outline on Graph Neural Networks",
        input={"topic": "Graph Neural Networks for Drug Discovery"},
    )

    resp = asyncio.run(agent.execute(req))

    assert isinstance(resp, AgentResponse)
    assert resp.status == ExecutionStatus.COMPLETED
    assert resp.agent_id == "outline_agent"
    assert "1. Title" in resp.result["outline"]
    assert resp.result["topic"] == "Graph Neural Networks for Drug Discovery"
    assert len(llm.history) == 1
    assert "Graph Neural Networks for Drug Discovery" in llm.history[0].prompt


def test_outline_agent_with_phase61_research_context():
    """Verify OutlineAgent consumes Phase 6.1 aggregated research ContextPackage."""
    llm = MockLLMService(default_response="Structured Outline with Literature Review & Gap Analysis.")
    agent = OutlineAgent(llm_service=llm)

    # Simulate Phase 6.1 aggregated context
    resp_review = AgentResponse(
        execution_id="ex-1",
        agent_id="literature_review_agent",
        status=ExecutionStatus.COMPLETED,
        result={"review": "Synthesized review on quantum algorithms."},
        sources=[{"paper_id": "p-1", "title": "Quantum Paper 1"}],
    )
    resp_gap = AgentResponse(
        execution_id="ex-2",
        agent_id="research_gap_agent",
        status=ExecutionStatus.COMPLETED,
        result={"gap_analysis": "Identified gap: Lack of error mitigation in noisy devices."},
        sources=[{"paper_id": "p-2", "title": "Quantum Paper 2"}],
    )

    req_ctx = ContextRequest(workspace_id="ws-quantum", query="Quantum Paper Outline")
    context_pkg = transform_agent_responses_to_context_package(
        request=req_ctx,
        agent_responses=[resp_review, resp_gap],
    )

    req = AgentRequest(
        workflow_id="wf-quantum-1",
        task_id="task-outline-2",
        execution_id="exec-outline-2",
        agent_id="outline_agent",
        objective="Quantum Computing Survey Outline",
        context=context_pkg,
    )

    resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.COMPLETED
    assert resp.result["context_summary_length"] > 0
    assert len(resp.sources) == 2
    source_ids = [s["paper_id"] for s in resp.sources]
    assert "p-1" in source_ids
    assert "p-2" in source_ids


def test_outline_agent_invalid_input():
    """Verify OutlineAgent returns FAILED status when topic and objective are empty."""
    agent = OutlineAgent(llm_service=MockLLMService())

    req = AgentRequest(
        workflow_id="wf-fail",
        task_id="task-fail",
        execution_id="exec-fail",
        agent_id="outline_agent",
        objective="   ",
        input={"topic": ""},
    )

    resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.FAILED
    assert "requires a non-empty research topic" in resp.error


# ============================================================================
# 2. Registry, Routing, and Dispatch Integration Tests
# ============================================================================


def test_outline_agent_registry_and_routing():
    """Verify OutlineAgent is registered in AgentRegistry and routed via capabilities."""
    registry = AgentRegistry()
    register_research_agents(registry, llm_service=MockLLMService())

    # Verify discovery
    agent = registry.get("outline_agent")
    assert agent is not None
    assert isinstance(agent, OutlineAgent)

    router = AgentRouter(registry=registry)

    # Route task requiring 'outline_generation'
    state: WorkflowState = {
        "workflow_id": "wf-route-outline",
        "status": WorkflowStatus.RUNNING,
        "pending_tasks": [
            {
                "task_id": "t-outline",
                "objective": "Generate research outline",
                "required_capabilities": ["outline_generation"],
                "input": {"topic": "AI Ethics"},
            }
        ],
        "current_task": None,
    }

    updated = router.route_next_task(state)
    assert updated["current_task"]["assigned_agent_id"] == "outline_agent"


def test_outline_agent_dispatch_execution():
    """Verify AgentDispatcher dispatches tasks to OutlineAgent successfully."""
    registry = AgentRegistry()
    register_research_agents(registry, llm_service=MockLLMService(default_response="Dispatched Outline Content."))

    router = AgentRouter(registry=registry)
    dispatcher = AgentDispatcher(registry=registry)

    state: WorkflowState = {
        "workflow_id": "wf-dispatch-outline",
        "iteration": 1,
        "status": WorkflowStatus.RUNNING,
        "pending_tasks": [
            {
                "task_id": "task_out_dispatch",
                "objective": "Outline paper on climate change AI",
                "required_capabilities": ["outline_generation"],
                "input": {"topic": "Climate Change AI"},
            }
        ],
        "current_task": None,
        "completed_tasks": [],
        "agent_results": [],
    }

    state.update(router.route_next_task(state))
    state.update(dispatcher.dispatch_task(state))

    assert len(state["agent_results"]) == 1
    resp = state["agent_results"][0]
    assert resp.agent_id == "outline_agent"
    assert resp.status == ExecutionStatus.COMPLETED
    assert "Dispatched Outline Content" in resp.result["outline"]
