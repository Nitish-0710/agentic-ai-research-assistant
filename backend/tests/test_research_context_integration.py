from __future__ import annotations

from app.ai.agents.contracts import AgentResponse, ExecutionStatus
from app.ai.workflows import (
    WorkflowState,
    WorkflowStatus,
    transform_agent_responses_to_context_package,
    update_workflow_research_context,
)
from app.platform.context_manager import ContextPackage, ContextRequest, ContextSelector


def test_transform_agent_responses_to_context_package():
    """Verify research agent responses are transformed into generic ContextPackage slices."""
    resp_search = AgentResponse(
        execution_id="exec-search-1",
        agent_id="literature_search_agent",
        status=ExecutionStatus.COMPLETED,
        result={
            "query": "quantum computing",
            "total_results": 2,
            "papers": [
                {"paper_id": "p-1", "title": "Quantum Supremacy Demo", "year": 2023},
                {"paper_id": "p-2", "title": "Fault-tolerant Qubits", "year": 2024},
            ],
        },
        sources=[
            {
                "paper_id": "p-1",
                "title": "Quantum Supremacy Demo",
                "url": "https://doi.org/1",
            },
            {
                "paper_id": "p-2",
                "title": "Fault-tolerant Qubits",
                "url": "https://doi.org/2",
            },
        ],
        evidence=[
            {"paper_id": "p-1", "snippet": "Demonstrated 53-qubit advantage."},
            {"paper_id": "p-2", "snippet": "Surface code error threshold reached."},
        ],
        confidence=0.9,
    )

    resp_analysis = AgentResponse(
        execution_id="exec-analysis-1",
        agent_id="paper_analysis_agent",
        status=ExecutionStatus.COMPLETED,
        result={
            "analysis": "Summary of findings and methodological breakdown.",
            "objective": "Analyze quantum papers",
        },
        sources=[
            {"paper_id": "p-1", "title": "Quantum Supremacy Demo"}
        ],  # Duplicate source to test deduplication
        evidence=[{"content": "Extracted methodology details."}],
        confidence=0.85,
    )

    req = ContextRequest(
        workspace_id="ws-quantum-1", query="Quantum Computing Overview"
    )
    pkg = transform_agent_responses_to_context_package(
        request=req,
        agent_responses=[resp_search, resp_analysis],
    )

    assert isinstance(pkg, ContextPackage)
    assert pkg.metadata["workspace_id"] == "ws-quantum-1"
    assert pkg.metadata["query"] == "Quantum Computing Overview"
    assert pkg.metadata["research_agent_results_count"] == 2
    assert pkg.metadata["source_count"] == 2  # Deduplicated from 3 total source items

    # Check workflow_results slice
    assert len(pkg.workflow_results) == 2
    res_search = pkg.workflow_results[0]
    assert res_search["agent_id"] == "literature_search_agent"
    assert res_search["status"] == "COMPLETED"
    assert res_search["confidence"] == 0.9

    # Check sources slice
    assert len(pkg.sources) == 2
    source_ids = [s["paper_id"] for s in pkg.sources]
    assert "p-1" in source_ids
    assert "p-2" in source_ids

    # Check documents slice
    assert len(pkg.documents) == 3


def test_update_workflow_research_context():
    """Verify update_workflow_research_context updates WorkflowState with aggregated research context."""
    resp_review = AgentResponse(
        execution_id="exec-review-1",
        agent_id="literature_review_agent",
        status=ExecutionStatus.COMPLETED,
        result={"review": "State of the art literature synthesis."},
        sources=[{"paper_id": "p-review-1", "title": "Synthesis Paper"}],
    )

    resp_gap = AgentResponse(
        execution_id="exec-gap-1",
        agent_id="research_gap_agent",
        status=ExecutionStatus.COMPLETED,
        result={"gap_analysis": "Identified gap: Lack of standardized benchmarks."},
    )

    state: WorkflowState = {
        "workflow_id": "wf-state-1",
        "workspace_id": "ws-state-1",
        "goal": "Write survey paper on AI benchmarks",
        "status": WorkflowStatus.RUNNING,
        "agent_results": [resp_review, resp_gap],
    }

    updated_state = update_workflow_research_context(state)
    context_pkg = updated_state.get("context")

    assert isinstance(context_pkg, ContextPackage)
    assert context_pkg.metadata["workspace_id"] == "ws-state-1"
    assert context_pkg.metadata["query"] == "Write survey paper on AI benchmarks"
    assert len(context_pkg.workflow_results) == 2
    assert len(context_pkg.sources) == 1
    assert context_pkg.sources[0]["paper_id"] == "p-review-1"


def test_downstream_context_selector_compatibility():
    """Verify ContextSelector retains workflow_results and sources for downstream writing agents."""
    resp = AgentResponse(
        execution_id="exec-1",
        agent_id="literature_search_agent",
        status=ExecutionStatus.COMPLETED,
        result={"papers": [{"paper_id": "p-10"}]},
        sources=[{"paper_id": "p-10", "title": "Paper 10"}],
    )

    req = ContextRequest(
        workspace_id="ws-select",
        required_sources=["workflow_results", "sources"],
        max_results=10,
    )
    full_pkg = transform_agent_responses_to_context_package(
        request=req,
        agent_responses=[resp],
    )

    selector = ContextSelector()
    selected_pkg = selector.select_context(
        package=full_pkg,
        required_sources=req.required_sources,
        max_results=req.max_results,
    )

    assert len(selected_pkg.workflow_results) == 1
    assert len(selected_pkg.sources) == 1
    assert selected_pkg.documents == []  # Filtered out by required_sources
