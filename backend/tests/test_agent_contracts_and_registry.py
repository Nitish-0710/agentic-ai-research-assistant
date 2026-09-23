from __future__ import annotations

import asyncio

import pytest
from app.ai.agents.base_agent import BaseAgent
from app.ai.agents.contracts import (
    AgentDefinition,
    AgentRequest,
    AgentResponse,
    AgentStatus,
    ExecutionStatus,
)
from app.ai.orchestrator.registry import AgentRegistry
from app.ai.orchestrator.validator import OutputValidator
from app.platform.context_manager.contracts import ContextPackage


# Dummy concrete agent for testing BaseAgent contract
class DummyResearchAgent(BaseAgent):
    async def execute(self, request: AgentRequest) -> AgentResponse:
        self.validate_request(request)
        return AgentResponse(
            execution_id=request.execution_id,
            agent_id=self.agent_id,
            status=ExecutionStatus.COMPLETED,
            result={"summary": f"Completed task: {request.objective}"},
            evidence=[{"snippet": "evidence snippet"}],
            sources=["source1.pdf"],
            confidence=0.95,
        )


def test_agent_status_and_execution_status_enums():
    """Verify enum values match authoritative TDD §21.6 and §26.4."""
    assert {s.value for s in AgentStatus} == {
        "AVAILABLE",
        "DISABLED",
        "INITIALIZING",
        "UNAVAILABLE",
    }
    assert {s.value for s in ExecutionStatus} == {
        "PENDING",
        "INITIALIZING",
        "RUNNING",
        "COMPLETED",
        "FAILED",
        "PARTIAL",
    }


def test_agent_definition_construction():
    """Verify AgentDefinition defaults and fields per TDD §21.3."""
    defn = AgentDefinition(
        agent_id="lit-search-01",
        name="LiteratureSearchAgent",
        version="1.0.0",
        capabilities=["literature_search", "academic_retrieval"],
        supported_inputs=["query", "year_range"],
        supported_outputs=["papers", "metadata"],
        allowed_tools=["academic_search"],
    )
    assert defn.agent_id == "lit-search-01"
    assert defn.name == "LiteratureSearchAgent"
    assert defn.version == "1.0.0"
    assert defn.status == AgentStatus.AVAILABLE
    assert "literature_search" in defn.capabilities
    assert defn.allowed_tools == ["academic_search"]


def test_agent_request_and_context_package_integration():
    """Verify AgentRequest integrates with Phase 2 ContextPackage per TDD §27

    and §30.3.
    """
    ctx = ContextPackage(
        documents=[{"title": "Paper A"}],
        memories=[{"key": "prior_finding"}],
        sources=["doc1.pdf"],
    )
    req = AgentRequest(
        workflow_id="wf-100",
        task_id="task-200",
        execution_id="exec-300",
        agent_id="lit-search-01",
        objective="Find relevant papers on federated learning",
        input={"query": "federated learning"},
        context=ctx,
        allowed_tools=["academic_search"],
    )
    assert req.workflow_id == "wf-100"
    assert req.task_id == "task-200"
    assert req.execution_id == "exec-300"
    assert req.agent_id == "lit-search-01"
    assert req.context.documents[0]["title"] == "Paper A"
    assert req.allowed_tools == ["academic_search"]


def test_agent_response_construction():
    """Verify AgentResponse attributes per TDD §30.4."""
    resp = AgentResponse(
        execution_id="exec-300",
        agent_id="lit-search-01",
        status=ExecutionStatus.COMPLETED,
        result={"found": 5},
        evidence=["paper-1-quote"],
        sources=["doi:10.1234/test"],
        confidence=0.88,
        warnings=["Rate limit approaching"],
        error=None,
    )
    assert resp.execution_id == "exec-300"
    assert resp.status == ExecutionStatus.COMPLETED
    assert resp.confidence == 0.88
    assert len(resp.sources) == 1
    assert resp.warnings == ["Rate limit approaching"]
    assert resp.error is None


def test_base_agent_execution_and_request_validation():
    """Verify BaseAgent interface execution and request validation per TDD §25

    and §28.4.
    """
    defn = AgentDefinition(
        agent_id="lit-search-01",
        name="LiteratureSearchAgent",
        version="1.0.0",
        capabilities=["literature_search"],
        allowed_tools=["academic_search"],
    )
    agent = DummyResearchAgent(defn)

    assert agent.agent_id == "lit-search-01"
    assert agent.name == "LiteratureSearchAgent"
    assert agent.version == "1.0.0"
    assert agent.capabilities == ["literature_search"]
    assert agent.allowed_tools == ["academic_search"]
    assert agent.status == AgentStatus.AVAILABLE

    # Valid request execution
    valid_req = AgentRequest(
        workflow_id="wf-1",
        task_id="t-1",
        execution_id="e-1",
        agent_id="lit-search-01",
        objective="Search papers",
        allowed_tools=["academic_search"],
    )
    resp = asyncio.run(agent.execute(valid_req))
    assert resp.status == ExecutionStatus.COMPLETED
    assert resp.execution_id == "e-1"
    assert "Completed task: Search papers" in resp.result["summary"]

    # Request targeted to wrong agent must fail validation
    mismatched_req = AgentRequest(
        workflow_id="wf-1",
        task_id="t-1",
        execution_id="e-1",
        agent_id="different-agent-id",
        objective="Search papers",
    )
    with pytest.raises(ValueError, match="does not match agent instance"):
        agent.validate_request(mismatched_req)

    # Request specifying unauthorized tool must fail validation
    unauthorized_tool_req = AgentRequest(
        workflow_id="wf-1",
        task_id="t-1",
        execution_id="e-1",
        agent_id="lit-search-01",
        objective="Search papers",
        allowed_tools=["unauthorized_db_tool"],
    )
    with pytest.raises(ValueError, match="tools not permitted"):
        agent.validate_request(unauthorized_tool_req)


def test_agent_registry_operations():
    """Verify AgentRegistry registration, retrieval, and unregistration per TDD

    §21.
    """
    registry = AgentRegistry()
    defn1 = AgentDefinition(
        agent_id="agent-1",
        name="Agent 1",
        version="1.0",
        capabilities=["cap1"],
        status=AgentStatus.AVAILABLE,
    )
    agent2 = DummyResearchAgent(
        AgentDefinition(
            agent_id="agent-2",
            name="Agent 2",
            version="1.0",
            capabilities=["cap2"],
            status=AgentStatus.AVAILABLE,
        )
    )

    # Register definition and agent instance
    registry.register(defn1)
    registry.register(agent2)

    assert len(registry.list_agents()) == 2
    assert registry.get_definition("agent-1") == defn1
    assert registry.get("agent-1") is None  # Registered as definition only
    assert registry.get("agent-2") is agent2
    assert registry.get_definition("agent-2") == agent2.definition

    # Unregister agent-1
    assert registry.unregister("agent-1") is True
    assert registry.get_definition("agent-1") is None
    assert len(registry.list_agents()) == 1

    # Unregister nonexistent
    assert registry.unregister("nonexistent") is False


def test_agent_registry_availability_filtering():
    """Verify filtering by AgentStatus per TDD §21.6."""
    registry = AgentRegistry()
    registry.register(
        AgentDefinition(
            agent_id="a-available",
            name="Available",
            version="1.0",
            status=AgentStatus.AVAILABLE,
        )
    )
    registry.register(
        AgentDefinition(
            agent_id="a-disabled",
            name="Disabled",
            version="1.0",
            status=AgentStatus.DISABLED,
        )
    )
    registry.register(
        AgentDefinition(
            agent_id="a-unavail",
            name="Unavailable",
            version="1.0",
            status=AgentStatus.UNAVAILABLE,
        )
    )
    registry.register(
        AgentDefinition(
            agent_id="a-init",
            name="Initializing",
            version="1.0",
            status=AgentStatus.INITIALIZING,
        )
    )

    available = registry.get_available_agents()
    assert len(available) == 1
    assert available[0].agent_id == "a-available"


def test_agent_registry_capability_candidate_discovery():
    """Verify capability-based discovery per TDD §24.4."""
    registry = AgentRegistry()
    registry.register(
        AgentDefinition(
            agent_id="search-agent",
            name="Literature Search",
            version="1.0",
            capabilities=["literature_search", "academic_retrieval"],
            status=AgentStatus.AVAILABLE,
        )
    )
    registry.register(
        AgentDefinition(
            agent_id="analysis-agent",
            name="Paper Analysis",
            version="1.0",
            capabilities=["paper_analysis", "methodology_review"],
            status=AgentStatus.AVAILABLE,
        )
    )
    registry.register(
        AgentDefinition(
            agent_id="disabled-search-agent",
            name="Search Backup",
            version="1.0",
            capabilities=["literature_search"],
            status=AgentStatus.DISABLED,
        )
    )

    # Single capability match
    candidates = registry.find_candidates(["literature_search"])
    assert len(candidates) == 1
    assert candidates[0].agent_id == "search-agent"

    # Multi-capability match
    candidates_multi = registry.find_candidates(
        ["literature_search", "academic_retrieval"]
    )
    assert len(candidates_multi) == 1
    assert candidates_multi[0].agent_id == "search-agent"

    # No match
    assert registry.find_candidates(["citation_generation"]) == []


def test_output_validator_valid_responses():
    """Verify OutputValidator validation of COMPLETED and PARTIAL responses

    per TDD §29.
    """
    validator = OutputValidator()

    # Valid COMPLETED response
    resp = AgentResponse(
        execution_id="exec-1",
        agent_id="agent-1",
        status=ExecutionStatus.COMPLETED,
        result={"summary": "all done"},
        evidence=["quote"],
        sources=["source.pdf"],
        confidence=0.9,
    )
    res = validator.validate(
        resp,
        expected_agent_id="agent-1",
        expected_execution_id="exec-1",
    )
    assert res.is_valid is True
    assert len(res.errors) == 0

    # Valid PARTIAL response
    partial_resp = AgentResponse(
        execution_id="exec-2",
        agent_id="agent-1",
        status=ExecutionStatus.PARTIAL,
        result={"partial": "data"},
        warnings=["Source 2 could not be reached"],
    )
    res_partial = validator.validate(partial_resp)
    assert res_partial.is_valid is True
    assert "Source 2 could not be reached" in res_partial.warnings


def test_output_validator_failure_consistency():
    """Verify FAILED status consistency per TDD §29.2."""
    validator = OutputValidator()

    # Valid FAILED response with error populated
    valid_failed = AgentResponse(
        execution_id="exec-1",
        agent_id="agent-1",
        status=ExecutionStatus.FAILED,
        error="API gateway timeout",
    )
    res = validator.validate(valid_failed)
    assert res.is_valid is True

    # Invalid FAILED response missing error description
    invalid_failed = AgentResponse(
        execution_id="exec-1",
        agent_id="agent-1",
        status=ExecutionStatus.FAILED,
        error=None,
    )
    res_inv = validator.validate(invalid_failed)
    assert res_inv.is_valid is False
    assert any("error' description is missing" in e for e in res_inv.errors)


def test_output_validator_structural_and_traceability_errors():
    """Verify structural checks and traceability verification per TDD §29.2

    and §30.9.
    """
    validator = OutputValidator()

    # Non-AgentResponse instance
    res = validator.validate("not an agent response")  # type: ignore
    assert res.is_valid is False
    assert "instance of AgentResponse" in res.errors[0]

    # Traceability mismatch
    resp = AgentResponse(
        execution_id="actual-exec",
        agent_id="actual-agent",
        status=ExecutionStatus.COMPLETED,
        result={},
    )
    res_trace = validator.validate(
        resp,
        expected_agent_id="expected-agent",
        expected_execution_id="expected-exec",
    )
    assert res_trace.is_valid is False
    assert any("Agent ID mismatch" in e for e in res_trace.errors)
    assert any("Execution ID mismatch" in e for e in res_trace.errors)

    # Invalid confidence range
    resp_bad_conf = AgentResponse(
        execution_id="exec-1",
        agent_id="agent-1",
        status=ExecutionStatus.COMPLETED,
        confidence=1.5,
    )
    res_conf = validator.validate(resp_bad_conf)
    assert res_conf.is_valid is False
    assert any("confidence' must be between 0.0 and 1.0" in e for e in res_conf.errors)
