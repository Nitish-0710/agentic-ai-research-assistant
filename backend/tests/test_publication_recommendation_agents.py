from __future__ import annotations

import asyncio
import pytest

from app.ai.agents import (
    AgentRequest,
    AgentResponse,
    ConferenceAgent,
    ExecutionStatus,
    JournalAgent,
)
from app.ai.llm import MockLLMService
from app.ai.orchestrator import (
    AgentDispatcher,
    AgentRegistry,
    AgentRouter,
    register_research_agents,
)
from app.ai.workflows.state import WorkflowState, WorkflowStatus
from app.platform.context_manager import ContextPackage


# ============================================================================
# 1. ConferenceAgent Tests
# ============================================================================


def test_conference_agent_initialization():
    """Verify ConferenceAgent default definition, ID, capabilities, and allowed_tools."""
    agent = ConferenceAgent()
    assert agent.agent_id == "conference_agent"
    assert agent.name == "Conference Recommendation Agent"
    assert "conference_recommendation" in agent.capabilities
    assert "venue_selection" in agent.capabilities
    assert agent.allowed_tools == ["venue_search"]


def test_conference_agent_execution():
    """Verify ConferenceAgent generates structured conference recommendation analysis with MockLLMService."""
    llm = MockLLMService(
        default_response="Recommended Candidate Venues:\n- Candidate Venue A (Focus on Policy Gradients)\n- Candidate Venue B (Robotics Focus)"
    )
    agent = ConferenceAgent(llm_service=llm)

    req = AgentRequest(
        workflow_id="wf-conf-1",
        task_id="task-conf-1",
        execution_id="exec-conf-1",
        agent_id="conference_agent",
        objective="Recommend conferences for deep reinforcement learning paper",
        input={
            "topic": "Deep Reinforcement Learning in Robotics",
            "research_area": "Artificial Intelligence",
            "abstract": "We present a novel policy gradient method for robot manipulation.",
            "keywords": ["RL", "robotics", "policy gradient"],
        },
    )

    resp = asyncio.run(agent.execute(req))

    assert isinstance(resp, AgentResponse)
    assert resp.status == ExecutionStatus.COMPLETED
    assert resp.agent_id == "conference_agent"
    assert "recommended_conferences" in resp.result
    assert len(resp.result["recommended_conferences"]) >= 1
    assert "relevance_scores" in resp.result
    assert "matching_criteria" in resp.result
    assert "quality_assessment" in resp.result
    assert resp.result["quality_assessment"]["topic_match"] == "High"
    assert "Unverified" in resp.result["quality_assessment"]["venue_info_completeness"]


def test_conference_agent_with_context():
    """Verify ConferenceAgent extracts project context from attached ContextPackage."""
    llm = MockLLMService(default_response="Context-based conference recommendations.")
    agent = ConferenceAgent(llm_service=llm)

    context = ContextPackage(
        workflow_results=[
            {
                "agent_id": "literature_review_agent",
                "result": {"review": "Comprehensive survey on Graph Neural Networks."},
            }
        ]
    )

    req = AgentRequest(
        workflow_id="wf-conf-ctx",
        task_id="task-conf-ctx",
        execution_id="exec-conf-ctx",
        agent_id="conference_agent",
        objective="Find venue for GNN survey",
        context=context,
    )

    resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.COMPLETED
    assert resp.result["quality_assessment"]["venue_info_completeness"] is not None


def test_conference_agent_failed_empty_input():
    """Verify ConferenceAgent returns FAILED status when topic and context are missing."""
    agent = ConferenceAgent()

    req = AgentRequest(
        workflow_id="wf-empty",
        task_id="task-empty",
        execution_id="exec-empty",
        agent_id="conference_agent",
        objective="",
        input={},
    )

    resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.FAILED
    assert "ConferenceAgent requires a research topic" in resp.error


# ============================================================================
# 2. JournalAgent Tests
# ============================================================================


def test_journal_agent_initialization():
    """Verify JournalAgent default definition, ID, capabilities, and allowed_tools."""
    agent = JournalAgent()
    assert agent.agent_id == "journal_agent"
    assert agent.name == "Journal Recommendation Agent"
    assert "journal_recommendation" in agent.capabilities
    assert "venue_selection" in agent.capabilities
    assert agent.allowed_tools == ["venue_search"]


def test_journal_agent_execution():
    """Verify JournalAgent generates structured journal recommendation analysis with MockLLMService."""
    llm = MockLLMService(
        default_response="Recommended Candidate Journals:\n- Candidate Journal A (Computer Vision Scope)\n- Candidate Journal B (Multimodal Learning Scope)"
    )
    agent = JournalAgent(llm_service=llm)

    req = AgentRequest(
        workflow_id="wf-journ-1",
        task_id="task-journ-1",
        execution_id="exec-journ-1",
        agent_id="journal_agent",
        objective="Recommend journals for vision-language models paper",
        input={
            "topic": "Vision-Language Models for Medical Imaging",
            "research_area": "Computer Vision",
            "abstract": "A multimodal transformer architecture for automated diagnostic reporting.",
            "keywords": ["multimodal", "transformers", "medical AI"],
        },
    )

    resp = asyncio.run(agent.execute(req))

    assert isinstance(resp, AgentResponse)
    assert resp.status == ExecutionStatus.COMPLETED
    assert resp.agent_id == "journal_agent"
    assert "recommended_journals" in resp.result
    assert len(resp.result["recommended_journals"]) >= 1
    assert "relevance_scores" in resp.result
    assert "matching_criteria" in resp.result
    assert "quality_assessment" in resp.result
    assert resp.result["quality_assessment"]["scope_match"] == "High"
    assert "Unverified" in resp.result["quality_assessment"]["journal_info_completeness"]


def test_journal_agent_with_context():
    """Verify JournalAgent extracts project context from attached ContextPackage."""
    llm = MockLLMService(default_response="Context-based journal recommendations.")
    agent = JournalAgent(llm_service=llm)

    context = ContextPackage(
        workflow_results=[
            {
                "agent_id": "research_gap_agent",
                "result": {"gap_analysis": "Lack of longitudinal studies in software reliability."},
            }
        ]
    )

    req = AgentRequest(
        workflow_id="wf-journ-ctx",
        task_id="task-journ-ctx",
        execution_id="exec-journ-ctx",
        agent_id="journal_agent",
        objective="Find journal for software reliability research",
        context=context,
    )

    resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.COMPLETED
    assert resp.result["quality_assessment"]["journal_info_completeness"] is not None


def test_journal_agent_failed_empty_input():
    """Verify JournalAgent returns FAILED status when topic and context are missing."""
    agent = JournalAgent()

    req = AgentRequest(
        workflow_id="wf-empty",
        task_id="task-empty",
        execution_id="exec-empty",
        agent_id="journal_agent",
        objective="",
        input={},
    )

    resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.FAILED
    assert "JournalAgent requires a research topic" in resp.error


# ============================================================================
# 3. Agent Registry & Routing Integration Tests
# ============================================================================


def test_publication_agents_registry_and_routing():
    """Verify ConferenceAgent and JournalAgent registration, routing, and dispatching."""
    llm = MockLLMService(default_response="Venue recommendations ready.")
    registry = AgentRegistry()
    register_research_agents(registry=registry, llm_service=llm)

    # Check retrieval from registry
    conf_agent = registry.get("conference_agent")
    journ_agent = registry.get("journal_agent")
    assert conf_agent is not None
    assert journ_agent is not None

    # Test candidate lookup via registry.find_candidates
    conf_candidates = registry.find_candidates(["conference_recommendation"])
    assert len(conf_candidates) >= 1
    assert any(c.agent_id == "conference_agent" for c in conf_candidates)

    journ_candidates = registry.find_candidates(["journal_recommendation"])
    assert len(journ_candidates) >= 1
    assert any(c.agent_id == "journal_agent" for c in journ_candidates)

    # Test routing via AgentRouter.route_next_task for ConferenceAgent
    router = AgentRouter(registry=registry)
    task_conf = {
        "task_id": "task-route-conf",
        "objective": "Find conference for AI research",
        "required_capabilities": ["conference_recommendation"],
        "input": {"topic": "Explainable AI"},
    }

    state_conf: WorkflowState = {
        "workflow_id": "wf-route-c",
        "pending_tasks": [task_conf],
        "status": WorkflowStatus.PENDING,
    }

    updated_conf = router.route_next_task(state_conf)
    assert updated_conf["current_task"]["assigned_agent_id"] == "conference_agent"

    # Test dispatching via AgentDispatcher.dispatch_task
    dispatcher = AgentDispatcher(registry=registry)
    state_conf.update(updated_conf)
    dispatch_res_conf = dispatcher.dispatch_task(state_conf)
    assert len(dispatch_res_conf["agent_results"]) == 1
    assert dispatch_res_conf["agent_results"][0].status == ExecutionStatus.COMPLETED

    # Test routing via AgentRouter.route_next_task for JournalAgent
    task_journ = {
        "task_id": "task-route-journ",
        "objective": "Find journal for AI research",
        "required_capabilities": ["journal_recommendation"],
        "input": {"topic": "Explainable AI"},
    }

    state_journ: WorkflowState = {
        "workflow_id": "wf-route-j",
        "pending_tasks": [task_journ],
        "status": WorkflowStatus.PENDING,
    }

    updated_journ = router.route_next_task(state_journ)
    assert updated_journ["current_task"]["assigned_agent_id"] == "journal_agent"

    # Test dispatching via AgentDispatcher.dispatch_task
    state_journ.update(updated_journ)
    dispatch_res_journ = dispatcher.dispatch_task(state_journ)
    assert len(dispatch_res_journ["agent_results"]) == 1
    assert dispatch_res_journ["agent_results"][0].status == ExecutionStatus.COMPLETED
