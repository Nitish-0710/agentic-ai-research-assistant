from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from app.ai.agents.base_agent import BaseAgent
from app.ai.agents.contracts import (
    AgentDefinition,
    AgentRequest,
    AgentResponse,
    ExecutionStatus,
)
from app.ai.llm.service import get_llm_service

if TYPE_CHECKING:
    from app.ai.llm.service import LLMService

logger = logging.getLogger(__name__)


def _extract_reviewer_inputs(request: AgentRequest) -> dict[str, Any]:
    """Extract manuscript, topic, abstract, methodology, results, citations, literature review, and context."""
    manuscript_text = (
        request.input.get("manuscript")
        or request.input.get("manuscript_text")
        or request.input.get("content")
        or request.input.get("draft")
        or request.input.get("text")
        or ""
    )
    topic = (
        request.input.get("topic")
        or request.input.get("research_topic")
        or request.objective
        or ""
    )
    abstract = request.input.get("abstract") or ""
    methodology = (
        request.input.get("methodology")
        or request.input.get("research_methodology")
        or ""
    )
    results = request.input.get("results") or request.input.get("research_results") or ""
    citations = request.input.get("citations") or request.input.get("references") or []
    literature_review = request.input.get("literature_review") or ""

    context_parts: list[str] = []
    if request.context:
        for res in request.context.workflow_results:
            if isinstance(res, dict):
                agent_id = res.get("agent_id", "")
                result_data = res.get("result", {})
                if isinstance(result_data, dict):
                    if "written_text" in result_data:
                        context_parts.append(
                            f"Draft Section ({agent_id}):\n{result_data['written_text']}"
                        )
                    if "review" in result_data:
                        context_parts.append(
                            f"Literature Review ({agent_id}):\n{result_data['review']}"
                        )
                    if "gap_analysis" in result_data:
                        context_parts.append(
                            f"Gap Analysis ({agent_id}):\n{result_data['gap_analysis']}"
                        )
                    if "analysis" in result_data:
                        context_parts.append(
                            f"Paper Analysis ({agent_id}):\n{result_data['analysis']}"
                        )

        if request.context.documents:
            for doc in request.context.documents[:5]:
                if isinstance(doc, dict):
                    txt = doc.get("content") or doc.get("snippet") or doc.get("title")
                    if txt:
                        context_parts.append(str(txt))
                else:
                    context_parts.append(str(doc))

    return {
        "manuscript_text": str(manuscript_text).strip(),
        "topic": str(topic).strip(),
        "abstract": str(abstract).strip(),
        "methodology": str(methodology).strip(),
        "results": str(results).strip(),
        "citations": citations if isinstance(citations, list) else [str(citations)],
        "literature_review": str(literature_review).strip(),
        "context_summary": "\n\n".join(context_parts),
    }


def _parse_suggestions(llm_text: str) -> list[str]:
    """Extract actionable improvement suggestions from LLM text output."""
    suggestions: list[str] = []
    in_suggestions_block = False
    for line in llm_text.splitlines():
        line_clean = line.strip()
        if not line_clean:
            continue
        if any(keyword in line_clean.lower() for keyword in ["suggestion", "recommendation", "improvement"]):
            in_suggestions_block = True
            continue
        if in_suggestions_block or line_clean.startswith(("-", "*", "•")) or (
            len(line_clean) > 2 and line_clean[0].isdigit() and line_clean[1] in (".", ")")
        ):
            cleaned = line_clean.lstrip("-*•0123456789.) ").strip()
            if cleaned and cleaned not in suggestions:
                suggestions.append(cleaned)

    if not suggestions:
        for line in llm_text.splitlines():
            line_clean = line.strip()
            if line_clean.startswith(("-", "*", "•")):
                cleaned = line_clean.lstrip("-*• ").strip()
                if cleaned:
                    suggestions.append(cleaned)

    return suggestions if suggestions else [llm_text.strip()]


def _extract_section_summary(llm_text: str, section_name: str) -> str:
    """Extract summary section corresponding to a specific evaluation dimension."""
    lines = llm_text.splitlines()
    capturing = False
    captured_lines: list[str] = []

    for line in lines:
        line_clean = line.strip()
        if section_name.lower() in line_clean.lower() and (
            line_clean.startswith(("#", "1", "2", "3", "4", "5", "6", "7", "-")) or ":" in line_clean
        ):
            capturing = True
            if ":" in line_clean:
                content_after = line_clean.split(":", 1)[1].strip()
                if content_after:
                    captured_lines.append(content_after)
            continue
        elif capturing:
            if line_clean.startswith(("#", "1.", "2.", "3.", "4.", "5.", "6.", "7.")) and not any(
                term in line_clean.lower() for term in [section_name.lower()]
            ):
                break
            if line_clean:
                captured_lines.append(line_clean)

    if captured_lines:
        return " ".join(captured_lines[:3])
    return f"Detailed {section_name.lower()} evaluation provided in reviewer comments."


class ReviewerAgent(BaseAgent):
    """Specialized agent for simulating academic peer-review feedback per TDD §25.4 and AAS §11.7.

    Evaluates research manuscripts, drafts, and project context across novelty, methodology,
    writing clarity, presentation, and citation quality using the existing LLM abstraction.
    Does NOT modify the manuscript or edit document content directly.
    Does NOT orchestrate other agents.
    """

    def __init__(
        self,
        definition: AgentDefinition | None = None,
        llm_service: LLMService | None = None,
    ) -> None:
        def_to_use = definition or AgentDefinition(
            agent_id="reviewer_agent",
            name="Reviewer Simulation Agent",
            version="1.0.0",
            capabilities=[
                "reviewer_simulation",
                "peer_review",
                "manuscript_evaluation",
            ],
            supported_inputs=[
                "manuscript",
                "manuscript_text",
                "content",
                "draft",
                "topic",
                "abstract",
                "methodology",
                "results",
                "citations",
                "literature_review",
            ],
            supported_outputs=[
                "reviewer_comments",
                "novelty_assessment",
                "methodology_assessment",
                "clarity_assessment",
                "presentation_assessment",
                "citation_assessment",
                "overall_assessment",
                "improvement_suggestions",
                "quality_assessment",
            ],
            allowed_tools=[],
        )
        super().__init__(definition=def_to_use, llm_service=llm_service)

    async def execute(self, request: AgentRequest) -> AgentResponse:
        """Execute reviewer simulation task."""
        self.validate_request(request)
        if request.input.get("team"):
            from app.ai.team import quality

            return await quality.review_paper(self, request)

        inputs = _extract_reviewer_inputs(request)
        manuscript_text = inputs["manuscript_text"]
        topic = inputs["topic"]

        if (
            not manuscript_text
            and not topic
            and not inputs["abstract"]
            and not inputs["methodology"]
            and not inputs["context_summary"]
        ):
            return AgentResponse(
                execution_id=request.execution_id,
                agent_id=self.agent_id,
                status=ExecutionStatus.FAILED,
                error="ReviewerAgent requires research manuscript text, draft content, topic, or context documents to perform reviewer evaluation.",
            )

        prompt_parts: list[str] = []
        if topic:
            prompt_parts.append(f"Research Topic: {topic}")
        if inputs["abstract"]:
            prompt_parts.append(f"Abstract: {inputs['abstract']}")
        if inputs["methodology"]:
            prompt_parts.append(f"Methodology: {inputs['methodology']}")
        if inputs["results"]:
            prompt_parts.append(f"Research Results: {inputs['results']}")
        if inputs["literature_review"]:
            prompt_parts.append(f"Literature Review: {inputs['literature_review']}")
        if inputs["citations"]:
            prompt_parts.append(f"Citations: {', '.join(inputs['citations'])}")
        if manuscript_text:
            prompt_parts.append(f"Manuscript Draft Content:\n{manuscript_text}")
        if inputs["context_summary"]:
            prompt_parts.append(f"Project Context:\n{inputs['context_summary']}")

        prompt = "\n\n".join(prompt_parts) + "\n\n"
        prompt += (
            "Tasks:\n"
            "1. Novelty: Evaluate the research contribution, originality, and research gap alignment.\n"
            "2. Methodology: Evaluate methodological correctness, experimental design, dataset suitability, and evaluation rigor.\n"
            "3. Writing & Clarity: Evaluate academic clarity, tone, structure, and grammar.\n"
            "4. Presentation: Evaluate formatting, logical organization, and visual/textual presentation quality.\n"
            "5. Citations: Evaluate citation completeness, relevance, and reference consistency.\n"
            "6. Overall Assessment: Provide an overall evaluation summary and rationale based on the reviewed evidence.\n"
            "7. Actionable Improvement Suggestions: List key recommendations for manuscript improvement.\n\n"
            "CONSTRAINTS: Do NOT modify the manuscript or edit any document directly. Provide objective, constructive peer-review feedback."
        )

        llm = self.llm_service or get_llm_service()
        try:
            llm_text = await llm.generate_text(
                prompt=prompt,
                system_prompt=(
                    "You are a rigorous senior academic peer reviewer evaluating a research paper manuscript for publication. "
                    "Provide clear, objective, structured reviewer comments and actionable suggestions across novelty, methodology, "
                    "clarity, presentation, and citations without modifying the source text."
                ),
            )
        except Exception as exc:
            logger.exception("ReviewerAgent LLM call failed", exc_info=exc)
            return AgentResponse(
                execution_id=request.execution_id,
                agent_id=self.agent_id,
                status=ExecutionStatus.FAILED,
                error=f"LLM reviewer simulation failed: {exc}",
            )

        evidence = list(request.context.documents) if request.context else []
        sources = list(request.context.sources) if request.context else []

        novelty_assessment = _extract_section_summary(llm_text, "Novelty")
        methodology_assessment = _extract_section_summary(llm_text, "Methodology")
        clarity_assessment = _extract_section_summary(llm_text, "Writing")
        presentation_assessment = _extract_section_summary(llm_text, "Presentation")
        citation_assessment = _extract_section_summary(llm_text, "Citation")
        overall_assessment = _extract_section_summary(llm_text, "Overall")
        improvement_suggestions = _parse_suggestions(llm_text)

        quality_assessment = {
    "review_completeness": (
        "Complete Manuscript Review"
        if manuscript_text
        else "Partial/Context Review"
    ),
    "dimensions_evaluated": [
        "novelty",
        "methodology",
        "clarity",
        "presentation",
        "citation",
    ],
}

        return AgentResponse(
            execution_id=request.execution_id,
            agent_id=self.agent_id,
            status=ExecutionStatus.COMPLETED,
            result={
                "reviewer_comments": llm_text,
                "novelty_assessment": novelty_assessment,
                "methodology_assessment": methodology_assessment,
                "clarity_assessment": clarity_assessment,
                "presentation_assessment": presentation_assessment,
                "citation_assessment": citation_assessment,
                "overall_assessment": overall_assessment,
                "improvement_suggestions": improvement_suggestions,
                "quality_assessment": quality_assessment,
                "topic": topic,
                "manuscript_evaluated": bool(manuscript_text),
                "context_used": bool(inputs["context_summary"]),
            },
            evidence=evidence,
            sources=sources,
            confidence=None,
        )
