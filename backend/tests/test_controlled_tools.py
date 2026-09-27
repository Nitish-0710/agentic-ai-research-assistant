from __future__ import annotations

import asyncio

import httpx
import pytest
from app.ai.agents.contracts import AgentDefinition, AgentRequest
from app.ai.tools import (
    AcademicPaper,
    AcademicSearchError,
    AcademicSearchResult,
    AcademicSearchTool,
    MockAcademicSearchProvider,
    SemanticScholarSearchProvider,
    ToolExecutionError,
    ToolNotFoundError,
    ToolPermissionError,
    ToolRegistry,
    ToolRequest,
    ToolResponse,
)
from app.core.config import get_settings


# ============================================================================
# 1. Tool Data Contract Tests
# ============================================================================


def test_tool_request_contract():
    """Verify ToolRequest initialization and default fields."""
    req = ToolRequest(tool_name="academic_search", agent_id="agent-123")
    assert req.tool_name == "academic_search"
    assert req.agent_id == "agent-123"
    assert req.input == {}
    assert req.request_id == ""
    assert req.metadata == {}

    custom_req = ToolRequest(
        tool_name="academic_search",
        agent_id="agent-456",
        input={"query": "quantum computing", "limit": 5},
        request_id="req-999",
        metadata={"trace_id": "tr-1"},
    )
    assert custom_req.input["query"] == "quantum computing"
    assert custom_req.input["limit"] == 5
    assert custom_req.request_id == "req-999"


def test_tool_response_contract():
    """Verify ToolResponse initialization and to_dict mappings."""
    resp = ToolResponse(
        tool_name="academic_search",
        success=True,
        result={"papers": []},
    )
    assert resp.tool_name == "academic_search"
    assert resp.success is True
    assert resp.error is None
    assert resp.result == {"papers": []}


def test_academic_paper_and_result_contracts():
    """Verify AcademicPaper and AcademicSearchResult serialization."""
    paper = AcademicPaper(
        paper_id="s2-1001",
        title="Transformer Architectures in AI",
        abstract="Comprehensive survey of attention mechanisms.",
        authors=["Vaswani et al."],
        year=2017,
        venue="NeurIPS",
        citation_count=50000,
        url="https://semanticscholar.org/paper/s2-1001",
        external_ids={"DOI": "10.5555/12345678"},
    )
    paper_dict = paper.to_dict()
    assert paper_dict["paper_id"] == "s2-1001"
    assert paper_dict["authors"] == ["Vaswani et al."]
    assert paper_dict["external_ids"]["DOI"] == "10.5555/12345678"

    result = AcademicSearchResult(
        query="transformers",
        total_results=1,
        papers=[paper],
        metadata={"source": "test"},
    )
    res_dict = result.to_dict()
    assert res_dict["query"] == "transformers"
    assert res_dict["total_results"] == 1
    assert len(res_dict["papers"]) == 1
    assert res_dict["papers"][0]["title"] == "Transformer Architectures in AI"


# ============================================================================
# 2. Tool Registry and Permission Validation Tests
# ============================================================================


def test_tool_registry_registration_and_retrieval():
    """Verify tool registration, listing, and retrieval in ToolRegistry."""
    registry = ToolRegistry()
    mock_provider = MockAcademicSearchProvider()
    tool = AcademicSearchTool(provider=mock_provider)

    assert registry.get("academic_search") is None
    assert registry.list_tools() == []

    registry.register(tool)
    assert registry.get("academic_search") is tool
    assert len(registry.list_tools()) == 1

    # Duplicate registration rejection
    with pytest.raises(ValueError, match="already registered"):
        registry.register(tool)

    # Unregister
    assert registry.unregister("academic_search") is True
    assert registry.get("academic_search") is None


def test_tool_registry_lookup_failure():
    """Verify ToolNotFoundError when executing an unregistered tool."""
    registry = ToolRegistry()
    req = ToolRequest(tool_name="nonexistent_tool", agent_id="agent-1")

    with pytest.raises(ToolNotFoundError, match="is not registered"):
        asyncio.run(registry.execute_tool(req))


def test_tool_registry_authorized_execution():
    """Verify tool execution succeeds when allowed_tools permits the tool."""
    registry = ToolRegistry()
    mock_provider = MockAcademicSearchProvider()
    tool = AcademicSearchTool(provider=mock_provider)
    registry.register(tool)

    agent_def = AgentDefinition(
        agent_id="lit_agent",
        name="Literature Search Agent",
        version="1.0.0",
        allowed_tools=["academic_search"],
    )
    agent_req = AgentRequest(
        workflow_id="wf-1",
        task_id="t-1",
        execution_id="ex-1",
        agent_id="lit_agent",
        objective="Search quantum papers",
        allowed_tools=agent_def.allowed_tools,
    )

    tool_req = ToolRequest(
        tool_name="academic_search",
        agent_id=agent_req.agent_id,
        input={"query": "quantum computing", "limit": 2},
    )

    resp = asyncio.run(
        registry.execute_tool(tool_req, allowed_tools=agent_req.allowed_tools)
    )
    assert resp.success is True
    assert resp.tool_name == "academic_search"
    assert resp.result["query"] == "quantum computing"


def test_tool_registry_unauthorized_execution_rejected():
    """Verify ToolPermissionError when agent attempts unauthorized tool execution."""
    registry = ToolRegistry()
    mock_provider = MockAcademicSearchProvider()
    tool = AcademicSearchTool(provider=mock_provider)
    registry.register(tool)

    # Agent is authorized only for 'file_reader', NOT 'academic_search'
    allowed_tools = ["file_reader"]

    tool_req = ToolRequest(
        tool_name="academic_search",
        agent_id="unauthorized_agent",
        input={"query": "secret research"},
    )

    with pytest.raises(ToolPermissionError, match="not authorized to execute tool"):
        asyncio.run(registry.execute_tool(tool_req, allowed_tools=allowed_tools))


# ============================================================================
# 3. Academic Search Tool & Mock Provider Tests
# ============================================================================


def test_academic_search_tool_request_validation():
    """Verify AcademicSearchTool validates input query parameter."""
    provider = MockAcademicSearchProvider()
    tool = AcademicSearchTool(provider=provider)

    # Blank query raises ToolExecutionError
    req_blank = ToolRequest(tool_name="academic_search", input={"query": "   "})
    with pytest.raises(ToolExecutionError, match="requires a non-empty 'query'"):
        asyncio.run(tool.execute(req_blank))

    # Missing query raises ToolExecutionError
    req_missing = ToolRequest(tool_name="academic_search", input={})
    with pytest.raises(ToolExecutionError, match="requires a non-empty 'query'"):
        asyncio.run(tool.execute(req_missing))


def test_mock_academic_search_provider_success():
    """Verify MockAcademicSearchProvider returns mock search results."""
    paper1 = AcademicPaper(paper_id="p1", title="Paper 1")
    paper2 = AcademicPaper(paper_id="p2", title="Paper 2")
    provider = MockAcademicSearchProvider(papers=[paper1, paper2])
    tool = AcademicSearchTool(provider=provider)

    req = ToolRequest(
        tool_name="academic_search",
        input={"query": "deep learning", "limit": 1},
    )
    resp = asyncio.run(tool.execute(req))

    assert resp.success is True
    assert resp.result["query"] == "deep learning"
    assert resp.result["total_results"] == 1
    assert resp.result["papers"][0]["title"] == "Paper 1"


def test_mock_academic_search_provider_empty_result():
    """Verify MockAcademicSearchProvider returns empty results safely."""
    provider = MockAcademicSearchProvider(papers=[])
    tool = AcademicSearchTool(provider=provider)

    req = ToolRequest(tool_name="academic_search", input={"query": "nonexistent_topic"})
    resp = asyncio.run(tool.execute(req))

    assert resp.success is True
    assert resp.result["total_results"] == 0
    assert resp.result["papers"] == []


def test_mock_academic_search_provider_failure():
    """Verify MockAcademicSearchProvider propagates AcademicSearchError."""
    provider = MockAcademicSearchProvider(
        raise_error=AcademicSearchError("Simulated API failure")
    )
    tool = AcademicSearchTool(provider=provider)

    req = ToolRequest(tool_name="academic_search", input={"query": "fail_test"})
    with pytest.raises(AcademicSearchError, match="Simulated API failure"):
        asyncio.run(tool.execute(req))


# ============================================================================
# 4. Semantic Scholar Provider HTTP Mocking Tests (Zero Live API Calls)
# ============================================================================


def test_semantic_scholar_provider_mapping():
    """Verify SemanticScholarSearchProvider maps API JSON to AcademicSearchResult using mock transport."""

    mock_json = {
        "total": 42,
        "data": [
            {
                "paperId": "s2-999",
                "title": "Graph Neural Networks in Drug Discovery",
                "abstract": "We explore GNNs for molecular property prediction.",
                "authors": [{"name": "Dr. Clara Oswald"}, {"name": "Dr. Amy Pond"}],
                "year": 2023,
                "venue": "Nature Machine Intelligence",
                "citationCount": 150,
                "url": "https://semanticscholar.org/paper/s2-999",
                "externalIds": {"ArXiv": "2301.00000", "DOI": "10.1038/s42256-023"},
            }
        ],
    }

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "api.semanticscholar.org"
        assert "query=graph+neural+networks" in str(request.url) or "query=graph" in str(request.url)
        return httpx.Response(200, json=mock_json)

    transport = httpx.MockTransport(handler)
    async_client = httpx.AsyncClient(transport=transport)

    provider = SemanticScholarSearchProvider(
        api_key="test-api-key", http_client=async_client
    )

    res = asyncio.run(provider.search(query="graph neural networks", limit=5))

    assert res.query == "graph neural networks"
    assert res.total_results == 42
    assert len(res.papers) == 1

    p = res.papers[0]
    assert p.paper_id == "s2-999"
    assert p.title == "Graph Neural Networks in Drug Discovery"
    assert p.authors == ["Dr. Clara Oswald", "Dr. Amy Pond"]
    assert p.year == 2023
    assert p.citation_count == 150
    assert p.external_ids["ArXiv"] == "2301.00000"


def test_semantic_scholar_provider_rate_limit_error_handling():
    """Verify SemanticScholarSearchProvider raises AcademicSearchError on HTTP 429."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, text="Rate limit exceeded")

    transport = httpx.MockTransport(handler)
    async_client = httpx.AsyncClient(transport=transport)

    provider = SemanticScholarSearchProvider(http_client=async_client)

    with pytest.raises(AcademicSearchError, match="rate limit exceeded"):
        asyncio.run(provider.search(query="rate limit test"))


def test_semantic_scholar_provider_configuration_key():
    """Verify SemanticScholarSearchProvider preserves API key from settings."""
    settings = get_settings()
    provider = SemanticScholarSearchProvider()
    assert provider.api_key == settings.semantic_scholar_api_key
