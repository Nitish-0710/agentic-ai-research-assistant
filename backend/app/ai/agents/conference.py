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


def _extract_conference_inputs(request: AgentRequest) -> dict[str, Any]:
    """Extract topic, abstract, keywords, methodology, and context from request."""
    topic = (
        request.input.get("topic")
        or request.input.get("research_topic")
        or request.objective
        or ""
    )
    abstract = request.input.get("abstract") or ""
    keywords = request.input.get("keywords") or []
    research_area = request.input.get("research_area") or request.input.get("area") or ""
    methodology = (
        request.input.get("methodology")
        or request.input.get("research_methodology")
        or ""
    )
    literature_review = request.input.get("literature_review") or ""

    context_parts: list[str] = []
    if request.context:
        for res in request.context.workflow_results:
            if isinstance(res, dict):
                result_data = res.get("result", {})
                if isinstance(result_data, dict):
                    if "review" in result_data:
                        context_parts.append(f"Literature Review: {result_data['review']}")
                    if "gap_analysis" in result_data:
                        context_parts.append(f"Gap Analysis: {result_data['gap_analysis']}")

        if request.context.documents:
            for doc in request.context.documents[:5]:
                if isinstance(doc, dict):
                    txt = doc.get("content") or doc.get("snippet") or doc.get("title")
                    if txt:
                        context_parts.append(str(txt))
                else:
                    context_parts.append(str(doc))

    return {
        "topic": str(topic).strip(),
        "abstract": str(abstract).strip(),
        "keywords": keywords if isinstance(keywords, list) else [str(keywords)],
        "research_area": str(research_area).strip(),
        "methodology": str(methodology).strip(),
        "literature_review": str(literature_review).strip(),
        "context_summary": "\n\n".join(context_parts),
    }


def _parse_recommendation_items(llm_text: str) -> list[str]:
    """Extract recommendation items from LLM text output without inventing verified metadata."""
    items: list[str] = []
    for line in llm_text.splitlines():
        line_clean = line.strip()
        if not line_clean:
            continue
        if line_clean.startswith(("-", "*", "•")) or (
            len(line_clean) > 2 and line_clean[0].isdigit() and line_clean[1] in (".", ")")
        ):
            cleaned = line_clean.lstrip("-*•0123456789.) ").strip()
            if cleaned:
                items.append(cleaned)
    return items if items else [llm_text.strip()]


class ConferenceAgent(BaseAgent):
    """Specialized agent for recommending relevant academic conferences per TDD §25.4 and AAS §11.5.

    Analyzes research topic, abstract, keywords, methodology, and project context using the existing LLM
    abstraction to generate conference recommendation analysis without inventing verified venue metadata
    or making unsupported publication guarantees.
    Does NOT orchestrate other agents.
    """

    def __init__(
        self,
        definition: AgentDefinition | None = None,
        llm_service: LLMService | None = None,
        tool_registry: Any | None = None,
    ) -> None:
        def_to_use = definition or AgentDefinition(
            agent_id="conference_agent",
            name="Conference Recommendation Agent",
            version="1.0.0",
            capabilities=["conference_recommendation", "venue_selection"],
            supported_inputs=[
                "topic",
                "abstract",
                "keywords",
                "research_area",
                "methodology",
                "literature_review",
            ],
            supported_outputs=[
                "recommended_conferences",
                "relevance_scores",
                "matching_criteria",
                "recommendation_explanation",
            ],
            allowed_tools=["venue_search"],
        )
        super().__init__(definition=def_to_use, llm_service=llm_service)
        self.tool_registry = tool_registry

    async def execute(self, request: AgentRequest) -> AgentResponse:
        """Execute conference recommendation task."""
        self.validate_request(request)
        if request.input.get("team") and self.tool_registry is not None:
            from app.ai.team import venues

            return await venues.recommend(self, request, "conference")

        inputs = _extract_conference_inputs(request)
        topic = inputs["topic"]

        if not topic and not inputs["context_summary"]:
            return AgentResponse(
                execution_id=request.execution_id,
                agent_id=self.agent_id,
                status=ExecutionStatus.FAILED,
                error="ConferenceAgent requires a research topic, objective, abstract, or context documents to generate recommendations.",
            )

        prompt = (
            f"Research Topic: {topic or 'Not explicitly provided'}\n"
            f"Research Area: {inputs['research_area'] or 'General Computer Science'}\n"
            f"Abstract: {inputs['abstract'] or 'None'}\n"
            f"Keywords: {', '.join(inputs['keywords']) if inputs['keywords'] else 'None'}\n"
            f"Methodology: {inputs['methodology'] or 'None'}\n\n"
        )
        if inputs["context_summary"]:
            prompt += f"Project Context:\n{inputs['context_summary']}\n\n"

        prompt += (
            "Tasks:\n"
            "1. Recommend suitable academic conferences for this research topic and scope.\n"
            "2. Detail matching criteria and scope alignment for each candidate conference.\n"
            "3. Explain the basis for each recommendation.\n"
            "4. Clearly highlight uncertainty where venue metadata is unverified.\n"
            "CONSTRAINTS: Do NOT guarantee publication acceptance or claim authoritative venue metadata without a verified data source."
        )

        llm = self.llm_service or get_llm_service()
        try:
            llm_text = await llm.generate_text(
                prompt=prompt,
                system_prompt=(
                    "You are an academic venue strategist and publication advisor. "
                    "Recommend candidate academic conferences based on research scope and methodology. "
                    "Avoid unsupported acceptance guarantees or claiming verified database metadata."
                ),
            )
        except Exception as exc:
            logger.exception("ConferenceAgent LLM call failed", exc_info=exc)
            return AgentResponse(
                execution_id=request.execution_id,
                agent_id=self.agent_id,
                status=ExecutionStatus.FAILED,
                error=f"LLM conference recommendation failed: {exc}",
            )

        evidence = list(request.context.documents) if request.context else []
        sources = list(request.context.sources) if request.context else []

        recommended_conferences = _parse_recommendation_items(llm_text)
        relevance_scores = {item: "Qualitative Match (LLM Analysis)" for item in recommended_conferences}
        matching_criteria = {
            item: "Derived from research scope, keywords, and methodology"
            for item in recommended_conferences
        }

        quality_assessment = {
            "topic_match": "High" if topic else "Moderate",
            "scope_match": "High" if (inputs["abstract"] or inputs["keywords"]) else "Moderate",
            "venue_info_completeness": "Unverified - No external database connected",
        }

        return AgentResponse(
            execution_id=request.execution_id,
            agent_id=self.agent_id,
            status=ExecutionStatus.COMPLETED,
            result={
                "recommended_conferences": recommended_conferences,
                "relevance_scores": relevance_scores,
                "matching_criteria": matching_criteria,
                "recommendation_explanation": llm_text,
                "quality_assessment": quality_assessment,
                "topic": topic,
                "research_area": inputs["research_area"],
            },
            evidence=evidence,
            sources=sources,
            confidence=0.85 if (topic and inputs["abstract"]) else 0.70,
        )
