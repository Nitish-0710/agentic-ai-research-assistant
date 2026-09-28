from __future__ import annotations

import asyncio
import pytest

from app.ai.agents import (
    AgentRequest,
    AgentResponse,
    CitationAgent,
    ExecutionStatus,
)
from app.ai.agents.citation import format_source_reference, validate_source_metadata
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
# 1. Initialization & Metadata Tests
# ============================================================================


def test_citation_agent_initialization():
    """Verify CitationAgent default definition, ID, capabilities, and allowed_tools."""
    agent = CitationAgent()
    assert agent.agent_id == "citation_agent"
    assert agent.name == "Citation Agent"
    assert "citation_generation" in agent.capabilities
    assert "reference_formatting" in agent.capabilities
    assert "citation_validation" in agent.capabilities
    assert agent.allowed_tools == []


# ============================================================================
# 2. Metadata Validation & Non-Fabrication Rule Tests
# ============================================================================


def test_validate_source_metadata_complete():
    """Verify validation returns complete status for fully populated source metadata."""
    source = {
        "title": "Attention Is All You Need",
        "authors": ["Ashish Vaswani", "Noam Shazeer"],
        "year": 2017,
        "venue": "NeurIPS",
        "doi": "10.5555/3295222.3295349",
    }
    val = validate_source_metadata(source)
    assert val["is_complete"] is True
    assert val["missing_fields"] == []
    assert val["deficiencies"] == []


def test_validate_source_metadata_incomplete():
    """Verify validation identifies missing fields and deficiencies without fabrication."""
    source = {
        "title": "Draft Research Note",
        # Missing authors, year, venue, doi
    }
    val = validate_source_metadata(source)
    assert val["is_complete"] is False
    assert "authors" in val["missing_fields"]
    assert "year" in val["missing_fields"]
    assert "venue" in val["missing_fields"]
    assert len(val["deficiencies"]) >= 3


# ============================================================================
# 3. Multi-Style Reference Formatting Tests
# ============================================================================


def test_format_source_reference_ieee():
    """Verify IEEE style citation formatting."""
    source = {
        "title": "Deep Residual Learning for Image Recognition",
        "authors": ["Kaiming He", "Xiangyu Zhang"],
        "year": 2016,
        "venue": "CVPR",
        "volume": "1",
        "pages": "770-778",
    }
    res = format_source_reference(source, style="IEEE", index=1)
    assert res["in_text"] == "[1]"
    assert "[1] Kaiming He, Xiangyu Zhang, \"Deep Residual Learning for Image Recognition,\"" in res["reference"]
    assert "CVPR" in res["reference"]
    assert "2016" in res["reference"]


def test_format_source_reference_apa():
    """Verify APA style citation formatting."""
    source = {
        "title": "Generative Adversarial Nets",
        "authors": ["Ian Goodfellow", "Jean Pouget-Abadie"],
        "year": 2014,
        "venue": "NeurIPS",
    }
    res = format_source_reference(source, style="APA", index=1)
    assert res["in_text"] == "(Goodfellow & Pouget-Abadie, 2014)"
    assert "Ian Goodfellow & Jean Pouget-Abadie (2014). Generative Adversarial Nets." in res["reference"]


def test_format_source_reference_acm():
    """Verify ACM style citation formatting."""
    source = {
        "title": "BERT: Pre-training of Deep Bidirectional Transformers",
        "authors": ["Jacob Devlin", "Ming-Wei Chang"],
        "year": 2019,
        "venue": "NAACL",
    }
    res = format_source_reference(source, style="ACM", index=2)
    assert res["in_text"] == "[2]"
    assert "[2] Jacob Devlin, Ming-Wei Chang. 2019. BERT: Pre-training of Deep Bidirectional Transformers." in res["reference"]


def test_format_source_reference_mla():
    """Verify MLA style citation formatting."""
    source = {
        "title": "Mastering the Game of Go",
        "authors": ["David Silver", "Aja Huang"],
        "year": 2016,
        "venue": "Nature",
    }
    res = format_source_reference(source, style="MLA", index=1)
    assert res["in_text"] == "(Silver)"
    assert "David Silver, et al. \"Mastering the Game of Go.\"" in res["reference"]


def test_format_source_reference_chicago():
    """Verify Chicago style citation formatting."""
    source = {
        "title": "Adam: A Method for Stochastic Optimization",
        "authors": ["Diederik P. Kingma", "Jimmy Ba"],
        "year": 2015,
        "venue": "ICLR",
    }
    res = format_source_reference(source, style="Chicago", index=1)
    assert res["in_text"] == "(Kingma 2015)"
    assert "Diederik P. Kingma et al.. \"Adam: A Method for Stochastic Optimization.\"" in res["reference"]


# ============================================================================
# 4. Agent Execution & LLM Integration Tests
# ============================================================================


def test_citation_agent_execution():
    """Verify CitationAgent execution produces structured output with MockLLMService."""
    llm = MockLLMService(default_response="Formatted Reference List:\n[1] Vaswani et al., 2017.")
    agent = CitationAgent(llm_service=llm)

    req = AgentRequest(
        workflow_id="wf-cite-1",
        task_id="task-cite-1",
        execution_id="exec-cite-1",
        agent_id="citation_agent",
        objective="Format references for transformer paper in IEEE style",
        input={
            "style": "IEEE",
            "sources": [
                {
                    "title": "Attention Is All You Need",
                    "authors": ["Vaswani et al."],
                    "year": 2017,
                    "venue": "NeurIPS",
                }
            ],
        },
    )

    resp = asyncio.run(agent.execute(req))

    assert isinstance(resp, AgentResponse)
    assert resp.status == ExecutionStatus.COMPLETED
    assert resp.agent_id == "citation_agent"
    assert resp.result["style"] == "IEEE"
    assert len(resp.result["in_text_citations"]) == 1
    assert resp.result["in_text_citations"][0] == "[1]"
    assert "formatted_citations" in resp.result
    assert "validation" in resp.result
    assert resp.result["validation"]["total_sources"] == 1


def test_citation_agent_with_context_package():
    """Verify CitationAgent extracts paper sources from attached ContextPackage."""
    llm = MockLLMService(default_response="APA Citations Generated.")
    agent = CitationAgent(llm_service=llm)

    context = ContextPackage(
        sources=[
            {
                "title": "ResNet Paper",
                "authors": ["He et al."],
                "year": 2016,
                "venue": "CVPR",
            }
        ]
    )

    req = AgentRequest(
        workflow_id="wf-cite-ctx",
        task_id="task-cite-ctx",
        execution_id="exec-cite-ctx",
        agent_id="citation_agent",
        objective="Generate APA citations from research context",
        input={"style": "APA"},
        context=context,
    )

    resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.COMPLETED
    assert resp.result["style"] == "APA"
    assert len(resp.result["in_text_citations"]) == 1
    assert "(He et al., 2016)" in resp.result["in_text_citations"][0]


def test_citation_agent_failed_execution_no_input():
    """Verify CitationAgent returns FAILED status when objective and input are empty."""
    agent = CitationAgent()

    req = AgentRequest(
        workflow_id="wf-empty",
        task_id="task-empty",
        execution_id="exec-empty",
        agent_id="citation_agent",
        objective="",
        input={},
    )

    resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.FAILED
    assert "CitationAgent requires paper metadata" in resp.error


# ============================================================================
# 5. Agent Registry & Routing Integration Tests
# ============================================================================


def test_citation_agent_registry_and_routing():
    """Verify CitationAgent registration and capability-based routing."""
    llm = MockLLMService(default_response="Citations ready.")
    registry = AgentRegistry()
    register_research_agents(registry=registry, llm_service=llm)

    # Check retrieval from registry
    agent = registry.get("citation_agent")
    assert agent is not None
    assert agent.agent_id == "citation_agent"

    # Test candidate lookup via registry
    candidates = registry.find_candidates(["citation_generation"])
    assert len(candidates) >= 1
    assert any(c.agent_id == "citation_agent" for c in candidates)

    # Test routing via AgentRouter.route_next_task
    router = AgentRouter(registry=registry)
    task = {
        "task_id": "task-route-cite",
        "objective": "Generate IEEE citations for deep learning papers",
        "required_capabilities": ["citation_generation"],
        "input": {
            "style": "IEEE",
            "sources": [{"title": "Deep Learning Survey", "authors": ["LeCun et al."], "year": 2015}],
        },
    }

    state: WorkflowState = {
        "pending_tasks": [task],
        "status": WorkflowStatus.PENDING,
    }

    updated = router.route_next_task(state)
    assert updated["current_task"]["assigned_agent_id"] == "citation_agent"

    # Test dispatching task through the existing dispatcher API
    dispatcher = AgentDispatcher(registry=registry)

    dispatch_state: WorkflowState = {
        "workflow_id": "wf-route",
        "iteration": 1,
        "current_task": updated["current_task"],
        "status": WorkflowStatus.RUNNING,
    }

    dispatch_result = dispatcher.dispatch_task(dispatch_state)

    assert len(dispatch_result["agent_results"]) == 1
    resp = dispatch_result["agent_results"][0]
    assert resp.status == ExecutionStatus.COMPLETED
    assert resp.result["style"] == "IEEE"
