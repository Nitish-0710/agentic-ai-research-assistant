from __future__ import annotations

import asyncio
import pytest

from app.ai.agents import (
    AgentRequest,
    AgentResponse,
    ExecutionStatus,
    ReviewerAgent,
)
from app.ai.llm import MockLLMService
from app.platform.context_manager import ContextPackage


def test_reviewer_agent_initialization():
    """Verify ReviewerAgent default definition, ID, capabilities, and allowed_tools."""
    agent = ReviewerAgent()
    assert agent.agent_id == "reviewer_agent"
    assert agent.name == "Reviewer Simulation Agent"
    assert "reviewer_simulation" in agent.capabilities
    assert "peer_review" in agent.capabilities
    assert "manuscript_evaluation" in agent.capabilities
    assert agent.allowed_tools == []


def test_reviewer_agent_normal_execution():
    """Verify ReviewerAgent generates structured reviewer evaluation with MockLLMService."""
    llm = MockLLMService(
        default_response=(
            "1. Novelty: Strong research contribution and novel approach.\n"
            "2. Methodology: Rigorous experimental methodology with benchmark evaluation.\n"
            "3. Writing & Clarity: Clear academic prose with logical organization.\n"
            "4. Presentation: Well-structured sections and readable figures.\n"
            "5. Citations: Comprehensive reference list covering key literature.\n"
            "6. Overall Assessment & Verdict: Accept with minor revisions.\n"
            "7. Actionable Improvement Suggestions:\n"
            "- Add baseline comparison with recent transformer architectures.\n"
            "- Clarify hyperparameter selection in section 4.2."
        )
    )
    agent = ReviewerAgent(llm_service=llm)

    req = AgentRequest(
        workflow_id="wf-rev-1",
        task_id="task-rev-1",
        execution_id="exec-rev-1",
        agent_id="reviewer_agent",
        objective="Simulate peer review for multi-agent LLM manuscript",
        input={
            "topic": "Multi-Agent Collaboration for AI Research",
            "manuscript": "We propose a multi-agent framework for automated research writing...",
            "abstract": "This paper presents a novel multi-agent architecture...",
            "methodology": "Empirical evaluation using benchmark tasks...",
            "citations": ["Smith et al., 2024", "Johnson et al., 2023"],
        },
    )

    resp = asyncio.run(agent.execute(req))

    assert isinstance(resp, AgentResponse)
    assert resp.status == ExecutionStatus.COMPLETED
    assert resp.agent_id == "reviewer_agent"
    assert "reviewer_comments" in resp.result
    assert "novelty_assessment" in resp.result
    assert "methodology_assessment" in resp.result
    assert "clarity_assessment" in resp.result
    assert "presentation_assessment" in resp.result
    assert "citation_assessment" in resp.result
    assert "overall_assessment" in resp.result
    assert "improvement_suggestions" in resp.result
    assert "quality_assessment" in resp.result
    assert resp.result["manuscript_evaluated"] is True


def test_reviewer_agent_structured_reviewer_feedback():
    """Verify ReviewerAgent structures reviewer feedback across evaluation dimensions."""
    llm = MockLLMService(
        default_response=(
            "Novelty: Good contribution to agentic systems.\n"
            "Methodology: Solid validation using standard benchmarks.\n"
            "Writing: Clear scholarly writing.\n"
            "Presentation: High quality structural presentation.\n"
            "Citation: Relevant citations provided.\n"
            "Overall: Minor Revision.\n"
            "Suggestions:\n"
            "- Expand discussion section."
        )
    )
    agent = ReviewerAgent(llm_service=llm)

    req = AgentRequest(
        workflow_id="wf-rev-struct",
        task_id="task-rev-struct",
        execution_id="exec-rev-struct",
        agent_id="reviewer_agent",
        objective="Review draft manuscript",
        input={
            "topic": "Autonomous Agent Design",
            "abstract": "Abstract of autonomous agent design.",
            "methodology": "Qualitative and quantitative study.",
        },
    )

    resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.COMPLETED
    assert resp.result["quality_assessment"]["review_completeness"] == "Partial/Context Review"
    assert "novelty" in resp.result["quality_assessment"]["dimensions_evaluated"]
    assert "methodology" in resp.result["quality_assessment"]["dimensions_evaluated"]
    assert isinstance(resp.result["improvement_suggestions"], list)
    assert len(resp.result["improvement_suggestions"]) >= 1


def test_reviewer_agent_context_usage():
    """Verify ReviewerAgent extracts and incorporates project context from attached ContextPackage."""
    llm = MockLLMService(default_response="Reviewer evaluation based on project context.")
    agent = ReviewerAgent(llm_service=llm)

    context = ContextPackage(
        workflow_results=[
            {
                "agent_id": "literature_review_agent",
                "result": {"review": "Survey of agentic research assistants."},
            },
            {
                "agent_id": "writing_agent",
                "result": {"written_text": "Draft section on methodology and architecture."},
            },
        ]
    )

    req = AgentRequest(
        workflow_id="wf-rev-ctx",
        task_id="task-rev-ctx",
        execution_id="exec-rev-ctx",
        agent_id="reviewer_agent",
        objective="Review workflow draft artifacts",
        context=context,
    )

    resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.COMPLETED
    assert resp.result["context_used"] is True
    assert resp.result["quality_assessment"]["review_completeness"] is not None


def test_reviewer_agent_failed_empty_input():
    """Verify ReviewerAgent returns FAILED status when manuscript, topic, and context are missing."""
    agent = ReviewerAgent()

    req = AgentRequest(
        workflow_id="wf-empty",
        task_id="task-empty",
        execution_id="exec-empty",
        agent_id="reviewer_agent",
        objective="",
        input={},
    )

    resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.FAILED
    assert "ReviewerAgent requires research manuscript text" in resp.error


def test_reviewer_agent_explicit_manuscript_not_modified():
    """Verify explicit requirement that ReviewerAgent does NOT modify manuscript content or input dict."""
    original_manuscript = "Original manuscript content for peer review simulation."
    input_dict = {
        "topic": "Quantum Computing Algorithms",
        "manuscript": original_manuscript,
        "abstract": "Original abstract text.",
    }

    llm = MockLLMService(default_response="Feedback on quantum computing paper.")
    agent = ReviewerAgent(llm_service=llm)

    req = AgentRequest(
        workflow_id="wf-nomod",
        task_id="task-nomod",
        execution_id="exec-nomod",
        agent_id="reviewer_agent",
        objective="Perform peer review",
        input=input_dict,
    )

    resp = asyncio.run(agent.execute(req))

    assert resp.status == ExecutionStatus.COMPLETED
    # Explicitly check input dict and manuscript string remain untouched
    assert req.input["manuscript"] == original_manuscript
    assert input_dict["manuscript"] == original_manuscript
    assert "written_text" not in resp.result
