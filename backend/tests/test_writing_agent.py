from __future__ import annotations

import asyncio

import pytest
from app.ai.agents import (
    AgentRequest,
    AgentResponse,
    ExecutionStatus,
    WritingAgent,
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
# 1. WritingAgent Contract & Initialization
# ============================================================================


def test_writing_agent_initialization():
    """Verify WritingAgent default definition, ID, capabilities, and allowed_tools."""
    agent = WritingAgent()
    assert agent.agent_id == "writing_agent"
    assert agent.name == "Academic Writing Agent"
    assert "academic_writing" in agent.capabilities
    assert "paper_drafting" in agent.capabilities
    assert "section_generation" in agent.capabilities
    assert agent.allowed_tools == []


# ============================================================================
# 2. Draft Generation Mode
# ============================================================================


def test_writing_agent_draft_from_topic():
    """Verify WritingAgent generates academic text from a topic + objective alone."""
    llm = MockLLMService(
        default_response=(
            "Abstract: This paper investigates graph-based drug discovery..."
        )
    )
    agent = WritingAgent(llm_service=llm)

    req = AgentRequest(
        workflow_id="wf-write-1",
        task_id="task-write-1",
        execution_id="exec-write-1",
        agent_id="writing_agent",
        objective="Write introduction for Graph Neural Networks paper",
        input={"topic": "Graph Neural Networks for Drug Discovery", "section": "Introduction"},
    )

    resp = asyncio.run(agent.execute(req))

    assert isinstance(resp, AgentResponse)
    assert resp.status == ExecutionStatus.COMPLETED
    assert resp.agent_id == "writing_agent"
    assert "written_text" in resp.result
    assert "Abstract" in resp.result["written_text"]
    assert resp.result["topic"] == "Graph Neural Networks for Drug Discovery"
    assert resp.result["section"] == "Introduction"
    assert resp.result["mode"] == "draft"
    assert resp.result["outline_used"] is False
    assert resp.result["context_used"] is False


def test_writing_agent_uses_outline_from_input():
    """Verify WritingAgent includes the provided outline in the LLM prompt."""
    llm = MockLLMService(default_response="Structured academic introduction section.")
    agent = WritingAgent(llm_service=llm)

    outline_text = (
        "1. Title & Abstract\n2. Introduction\n3. Literature Review\n"
        "4. Methodology\n5. Results\n6. Conclusion"
    )

    req = AgentRequest(
        workflow_id="wf-write-2",
        task_id="task-write-2",
        execution_id="exec-write-2",
        agent_id="writing_agent",
        objective="Draft Introduction",
        input={
            "topic": "AI Ethics in Healthcare",
            "outline": outline_text,
            "section": "Introduction",
        },
    )

    resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.COMPLETED
    assert resp.result["outline_used"] is True
    # The LLM should have received the outline text in the prompt
    assert "Paper Outline" in llm.history[0].prompt
    assert "1. Title & Abstract" in llm.history[0].prompt


# ============================================================================
# 3. Improvement Mode
# ============================================================================


def test_writing_agent_improve_mode():
    """Verify WritingAgent refines an existing draft in 'improve' mode."""
    llm = MockLLMService(
        default_response="Improved: The methodology employs a rigorous GNN architecture..."
    )
    agent = WritingAgent(llm_service=llm)

    req = AgentRequest(
        workflow_id="wf-write-3",
        task_id="task-write-3",
        execution_id="exec-write-3",
        agent_id="writing_agent",
        objective="Improve Methodology section",
        input={
            "topic": "GNN for Molecular Biology",
            "mode": "improve",
            "draft": "The method uses GNNs to process molecular data.",
            "section": "Methodology",
        },
    )

    resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.COMPLETED
    assert resp.result["mode"] == "improve"
    assert "Improved" in resp.result["written_text"]
    # Prompt should contain the draft text and the improve instruction
    prompt_sent = llm.history[0].prompt
    assert "Draft to Improve" in prompt_sent
    assert "The method uses GNNs" in prompt_sent


# ============================================================================
# 4. Phase 6.1 Research Context Integration
# ============================================================================


def test_writing_agent_consumes_phase61_research_context():
    """Verify WritingAgent correctly consumes a Phase 6.1 ContextPackage."""
    llm = MockLLMService(
        default_response="Academic text grounded in literature review and gap analysis."
    )
    agent = WritingAgent(llm_service=llm)

    resp_review = AgentResponse(
        execution_id="ex-1",
        agent_id="literature_review_agent",
        status=ExecutionStatus.COMPLETED,
        result={"review": "Comprehensive review of quantum error correction literature."},
        sources=[{"paper_id": "p-1", "title": "Quantum Paper 1"}],
    )
    resp_gap = AgentResponse(
        execution_id="ex-2",
        agent_id="research_gap_agent",
        status=ExecutionStatus.COMPLETED,
        result={"gap_analysis": "Gap: Limited work on low-qubit error mitigation."},
        sources=[{"paper_id": "p-2", "title": "Quantum Paper 2"}],
    )

    req_ctx = ContextRequest(workspace_id="ws-quantum", query="Quantum Computing Writing")
    context_pkg = transform_agent_responses_to_context_package(
        request=req_ctx,
        agent_responses=[resp_review, resp_gap],
    )

    req = AgentRequest(
        workflow_id="wf-write-4",
        task_id="task-write-4",
        execution_id="exec-write-4",
        agent_id="writing_agent",
        objective="Write literature review section",
        input={"topic": "Quantum Error Correction", "section": "Literature Review"},
        context=context_pkg,
    )

    resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.COMPLETED
    assert resp.result["context_used"] is True
    assert len(resp.sources) == 2
    source_ids = [s["paper_id"] for s in resp.sources]
    assert "p-1" in source_ids
    assert "p-2" in source_ids

    # Verify context was passed to the LLM
    prompt_sent = llm.history[0].prompt
    assert "Literature Review" in prompt_sent
    assert "Research Context" in prompt_sent


def test_writing_agent_extracts_outline_from_context_workflow_results():
    """Verify WritingAgent extracts outline from ContextPackage.workflow_results."""
    llm = MockLLMService(default_response="Section text generated from outline in context.")
    agent = WritingAgent(llm_service=llm)

    # Simulate an OutlineAgent result inside the context
    resp_outline = AgentResponse(
        execution_id="ex-outline",
        agent_id="outline_agent",
        status=ExecutionStatus.COMPLETED,
        result={"outline": "1. Intro\n2. Methods\n3. Results\n4. Discussion"},
        sources=[],
    )

    req_ctx = ContextRequest(workspace_id="ws-ml", query="ML paper writing")
    context_pkg = transform_agent_responses_to_context_package(
        request=req_ctx,
        agent_responses=[resp_outline],
    )

    req = AgentRequest(
        workflow_id="wf-write-5",
        task_id="task-write-5",
        execution_id="exec-write-5",
        agent_id="writing_agent",
        objective="Write based on outline from context",
        input={"topic": "Machine Learning Fairness"},
        context=context_pkg,
    )

    resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.COMPLETED
    assert resp.result["outline_used"] is True
    assert "Paper Outline" in llm.history[0].prompt


# ============================================================================
# 5. Error Handling
# ============================================================================


def test_writing_agent_missing_topic_fails():
    """Verify WritingAgent returns FAILED when no topic or objective is supplied."""
    agent = WritingAgent(llm_service=MockLLMService())

    req = AgentRequest(
        workflow_id="wf-fail",
        task_id="task-fail",
        execution_id="exec-fail",
        agent_id="writing_agent",
        objective="   ",
        input={"topic": ""},
    )

    resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.FAILED
    assert "requires a non-empty research topic" in resp.error


def test_writing_agent_llm_error_returns_failed():
    """Verify WritingAgent returns FAILED when the LLM raises an exception."""
    from unittest.mock import AsyncMock, patch

    agent = WritingAgent(llm_service=MockLLMService())

    req = AgentRequest(
        workflow_id="wf-err",
        task_id="task-err",
        execution_id="exec-err",
        agent_id="writing_agent",
        objective="Write something",
        input={"topic": "Test Topic"},
    )

    with patch.object(
        agent.llm_service,
        "generate_text",
        new=AsyncMock(side_effect=RuntimeError("LLM unavailable")),
    ):
        resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.FAILED
    assert "LLM writing generation failed" in resp.error


# ============================================================================
# 6. Registry, Routing, and Dispatch Integration
# ============================================================================


def test_writing_agent_registered_in_registry():
    """Verify WritingAgent is registered in AgentRegistry via register_research_agents."""
    registry = AgentRegistry()
    register_research_agents(registry, llm_service=MockLLMService())

    agent = registry.get("writing_agent")
    assert agent is not None
    assert isinstance(agent, WritingAgent)


def test_writing_agent_routed_by_capability():
    """Verify AgentRouter routes 'academic_writing' capability to WritingAgent."""
    registry = AgentRegistry()
    register_research_agents(registry, llm_service=MockLLMService())
    router = AgentRouter(registry=registry)

    state: WorkflowState = {
        "workflow_id": "wf-route-write",
        "status": WorkflowStatus.RUNNING,
        "pending_tasks": [
            {
                "task_id": "t-write",
                "objective": "Draft literature review section",
                "required_capabilities": ["academic_writing"],
                "input": {"topic": "AI in Medicine", "section": "Literature Review"},
            }
        ],
        "current_task": None,
    }

    updated = router.route_next_task(state)
    assert updated["current_task"]["assigned_agent_id"] == "writing_agent"


def test_writing_agent_dispatch_execution():
    """Verify AgentDispatcher dispatches tasks to WritingAgent successfully."""
    registry = AgentRegistry()
    register_research_agents(
        registry,
        llm_service=MockLLMService(default_response="Dispatched academic text output."),
    )
    router = AgentRouter(registry=registry)
    dispatcher = AgentDispatcher(registry=registry)

    state: WorkflowState = {
        "workflow_id": "wf-dispatch-write",
        "iteration": 1,
        "status": WorkflowStatus.RUNNING,
        "pending_tasks": [
            {
                "task_id": "task_write_dispatch",
                "objective": "Draft the abstract for AI paper",
                "required_capabilities": ["academic_writing"],
                "input": {"topic": "AI Governance", "section": "Abstract"},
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
    assert resp.agent_id == "writing_agent"
    assert resp.status == ExecutionStatus.COMPLETED
    assert "Dispatched academic text output" in resp.result["written_text"]
