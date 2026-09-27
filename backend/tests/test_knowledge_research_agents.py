from __future__ import annotations

import asyncio

import pytest
from app.ai.agents import (
    AgentRequest,
    AgentResponse,
    ExecutionStatus,
    LiteratureReviewAgent,
    LiteratureSearchAgent,
    PaperAnalysisAgent,
    ResearchGapAgent,
)
from app.ai.llm import MockLLMService
from app.ai.tools import (
    AcademicPaper,
    AcademicSearchError,
    AcademicSearchTool,
    MockAcademicSearchProvider,
    ToolRegistry,
)
from app.platform.context_manager.contracts import ContextPackage


# ============================================================================
# 1. Literature Search Agent Tests
# ============================================================================


def test_literature_search_agent_valid_execution():
    """Verify LiteratureSearchAgent executes search via ToolRegistry and returns structured AgentResponse."""
    paper1 = AcademicPaper(
        paper_id="p1",
        title="Attention Is All You Need",
        abstract="Transformer architecture intro.",
        year=2017,
        url="https://arxiv.org/abs/1706.03762",
    )
    provider = MockAcademicSearchProvider(papers=[paper1])
    tool = AcademicSearchTool(provider=provider)

    registry = ToolRegistry()
    registry.register(tool)

    agent = LiteratureSearchAgent(tool_registry=registry)

    req = AgentRequest(
        workflow_id="wf-1",
        task_id="task-1",
        execution_id="exec-1",
        agent_id="literature_search_agent",
        objective="Find transformer architecture papers",
        input={"query": "transformers", "limit": 5},
        allowed_tools=["academic_search"],
    )

    resp = asyncio.run(agent.execute(req))

    assert isinstance(resp, AgentResponse)
    assert resp.status == ExecutionStatus.COMPLETED
    assert resp.result["query"] == "transformers"
    assert resp.result["total_results"] == 1
    assert len(resp.result["papers"]) == 1
    assert resp.result["papers"][0]["title"] == "Attention Is All You Need"
    assert len(resp.sources) == 1
    assert resp.sources[0]["paper_id"] == "p1"


def test_literature_search_agent_invalid_input():
    """Verify LiteratureSearchAgent returns FAILED status when query is missing or empty."""
    registry = ToolRegistry()
    agent = LiteratureSearchAgent(tool_registry=registry)

    req = AgentRequest(
        workflow_id="wf-1",
        task_id="task-1",
        execution_id="exec-2",
        agent_id="literature_search_agent",
        objective="   ",
        input={"query": ""},
        allowed_tools=["academic_search"],
    )

    resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.FAILED
    assert "requires a non-empty search query" in resp.error


def test_literature_search_agent_unauthorized_tool_access():
    """Verify LiteratureSearchAgent rejects tools outside its allowed tool set."""
    registry = ToolRegistry()
    registry.register(AcademicSearchTool(provider=MockAcademicSearchProvider()))

    agent = LiteratureSearchAgent(tool_registry=registry)

    # Agent definition has allowed_tools=['academic_search'], but request.allowed_tools excludes it
    req = AgentRequest(
        workflow_id="wf-1",
        task_id="task-1",
        execution_id="exec-3",
        agent_id="literature_search_agent",
        objective="Search papers",
        input={"query": "quantum"},
        allowed_tools=["other_tool"],
    )

    with pytest.raises(ValueError, match="not permitted for agent"):
        asyncio.run(agent.execute(req))


def test_literature_search_agent_tool_failure_handling():
    """Verify LiteratureSearchAgent handles tool execution failures cleanly."""
    failing_provider = MockAcademicSearchProvider(
        raise_error=AcademicSearchError("Simulated API rate limit")
    )
    registry = ToolRegistry()
    registry.register(AcademicSearchTool(provider=failing_provider))

    agent = LiteratureSearchAgent(tool_registry=registry)

    req = AgentRequest(
        workflow_id="wf-1",
        task_id="task-1",
        execution_id="exec-4",
        agent_id="literature_search_agent",
        objective="Search deep learning",
        input={"query": "deep learning"},
        allowed_tools=["academic_search"],
    )

    resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.FAILED
    assert "Simulated API rate limit" in resp.error


# ============================================================================
# 2. Paper Analysis Agent Tests
# ============================================================================


def test_paper_analysis_agent_valid_execution():
    """Verify PaperAnalysisAgent analyzes paper text using MockLLMService."""
    llm = MockLLMService(default_response="Key Contribution: Introduced new model architecture.")
    agent = PaperAnalysisAgent(llm_service=llm)

    req = AgentRequest(
        workflow_id="wf-2",
        task_id="task-2",
        execution_id="exec-5",
        agent_id="paper_analysis_agent",
        objective="Analyze paper methodology and findings",
        input={"paper_text": "Abstract: We propose a novel neural architecture..."},
    )

    resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.COMPLETED
    assert "Key Contribution" in resp.result["analysis"]
    assert len(llm.history) == 1
    assert "Abstract: We propose" in llm.history[0].prompt


def test_paper_analysis_agent_with_context_documents():
    """Verify PaperAnalysisAgent extracts text from request ContextPackage."""
    llm = MockLLMService(default_response="Context paper analysis output.")
    agent = PaperAnalysisAgent(llm_service=llm)

    context = ContextPackage(
        documents=[
            {"content": "Chunk 1: Quantum advantage demonstrated in 50-qubit processor."},
            {"content": "Chunk 2: Error mitigation applied to reduce decoherence."},
        ],
        sources=[{"document_id": "doc-100", "file_name": "quantum_paper.pdf"}],
    )

    req = AgentRequest(
        workflow_id="wf-2",
        task_id="task-2",
        execution_id="exec-6",
        agent_id="paper_analysis_agent",
        objective="Analyze quantum paper context",
        context=context,
    )

    resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.COMPLETED
    assert resp.result["document_count"] == 2
    assert len(resp.sources) == 1
    assert resp.sources[0]["file_name"] == "quantum_paper.pdf"


def test_paper_analysis_agent_missing_input_error():
    """Verify PaperAnalysisAgent fails when no paper text or context is provided."""
    agent = PaperAnalysisAgent(llm_service=MockLLMService())

    req = AgentRequest(
        workflow_id="wf-2",
        task_id="task-2",
        execution_id="exec-7",
        agent_id="paper_analysis_agent",
        objective="Analyze paper",
        input={},
    )

    resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.FAILED
    assert "requires paper text or context" in resp.error


# ============================================================================
# 3. Literature Review Agent Tests
# ============================================================================


def test_literature_review_agent_valid_execution():
    """Verify LiteratureReviewAgent synthesizes review using MockLLMService."""
    llm = MockLLMService(default_response="Literature Review: The domain is split into two major paradigms.")
    agent = LiteratureReviewAgent(llm_service=llm)

    papers = [
        {"title": "Paper A", "abstract": "Focuses on supervised learning."},
        {"title": "Paper B", "abstract": "Focuses on self-supervised pretraining."},
    ]

    req = AgentRequest(
        workflow_id="wf-3",
        task_id="task-3",
        execution_id="exec-8",
        agent_id="literature_review_agent",
        objective="Synthesize literature review on machine learning paradigms",
        input={"papers": papers},
    )

    resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.COMPLETED
    assert "Literature Review" in resp.result["review"]
    assert resp.result["material_count"] == 2
    assert len(resp.evidence) == 2


def test_literature_review_agent_missing_materials():
    """Verify LiteratureReviewAgent fails when no materials or context are provided."""
    agent = LiteratureReviewAgent(llm_service=MockLLMService())

    req = AgentRequest(
        workflow_id="wf-3",
        task_id="task-3",
        execution_id="exec-9",
        agent_id="literature_review_agent",
        objective="Synthesize review",
        input={},
    )

    resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.FAILED
    assert "requires research materials or context" in resp.error


# ============================================================================
# 4. Research Gap Agent Tests
# ============================================================================


def test_research_gap_agent_valid_execution():
    """Verify ResearchGapAgent identifies research gaps using MockLLMService."""
    llm = MockLLMService(default_response="Research Gap 1: Lack of benchmark datasets for multi-modal tasks.")
    agent = ResearchGapAgent(llm_service=llm)

    req = AgentRequest(
        workflow_id="wf-4",
        task_id="task-4",
        execution_id="exec-10",
        agent_id="research_gap_agent",
        objective="Identify research gaps in multi-modal AI",
        input={"literature_data": "Summary of current multi-modal models and their evaluation limits."},
    )

    resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.COMPLETED
    assert "Research Gap 1" in resp.result["gap_analysis"]
    assert resp.result["objective"] == "Identify research gaps in multi-modal AI"


def test_research_gap_agent_missing_input():
    """Verify ResearchGapAgent fails when no literature data or context is provided."""
    agent = ResearchGapAgent(llm_service=MockLLMService())

    req = AgentRequest(
        workflow_id="wf-4",
        task_id="task-4",
        execution_id="exec-11",
        agent_id="research_gap_agent",
        objective="Identify research gaps",
        input={},
    )

    resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.FAILED
    assert "requires literature material or context" in resp.error


# ============================================================================
# 5. BaseAgent Request Validation Edge Cases
# ============================================================================


def test_agent_id_mismatch_validation():
    """Verify BaseAgent validate_request raises ValueError when target agent_id does not match."""
    agent = PaperAnalysisAgent(llm_service=MockLLMService())

    req = AgentRequest(
        workflow_id="wf-5",
        task_id="task-5",
        execution_id="exec-12",
        agent_id="different_agent_id",
        objective="Analyze paper",
    )

    with pytest.raises(ValueError, match="does not match agent instance"):
        asyncio.run(agent.execute(req))
