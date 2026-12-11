from __future__ import annotations

import logging
from typing import TYPE_CHECKING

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
    from app.platform.context_manager.manager import ProjectContextManager

logger = logging.getLogger(__name__)


class LiteratureReviewAgent(BaseAgent):
    """Specialized research agent for synthesizing literature reviews per TDD §25.4."""

    def __init__(
        self,
        definition: AgentDefinition | None = None,
        llm_service: LLMService | None = None,
        context_manager: ProjectContextManager | None = None,
    ) -> None:
        def_to_use = definition or AgentDefinition(
            agent_id="literature_review_agent",
            name="Literature Review Agent",
            version="1.0.0",
            capabilities=["literature_review", "synthesis"],
            allowed_tools=[],
        )
        super().__init__(definition=def_to_use, llm_service=llm_service)
        self.context_manager = context_manager

    async def execute(self, request: AgentRequest) -> AgentResponse:
        """Execute literature synthesis and review generation task."""
        self.validate_request(request)
        if request.input.get("team"):
            from app.ai.team import knowledge

            return await knowledge.review_literature(self, request)

        papers = request.input.get("papers") or (
            request.context.documents if request.context else []
        )
        materials_text = request.input.get("materials_text") or request.input.get("content")

        if not materials_text and papers:
            lines = []
            for p in papers:
                if isinstance(p, dict):
                    title = p.get("title", "Untitled")
                    abstract = p.get("abstract") or p.get("content") or ""
                    lines.append(f"Title: {title}\nContent: {abstract}")
                else:
                    lines.append(str(p))
            materials_text = "\n---\n".join(lines)

        if not materials_text or not str(materials_text).strip():
            return AgentResponse(
                execution_id=request.execution_id,
                agent_id=self.agent_id,
                status=ExecutionStatus.FAILED,
                error="LiteratureReviewAgent requires research materials or context documents to synthesize.",
            )

        llm = self.llm_service or get_llm_service()
        prompt = (
            f"Objective: {request.objective}\n\n"
            f"Synthesize the following literature materials into a structured Literature Review:\n{materials_text}\n\n"
            "Structure your synthesis into:\n"
            "1. Executive Summary\n"
            "2. Major Research Themes & Consensus\n"
            "3. Methodological Comparisons\n"
            "4. Open Questions & Future Outlook"
        )

        try:
            synthesis = await llm.generate_text(
                prompt=prompt,
                system_prompt="You are a senior research scientist writing a comprehensive literature review.",
            )
        except Exception as exc:
            logger.exception("Literature review LLM generation failed", exc_info=exc)
            return AgentResponse(
                execution_id=request.execution_id,
                agent_id=self.agent_id,
                status=ExecutionStatus.FAILED,
                error=f"LLM literature review generation failed: {exc}",
            )

        sources = list(request.context.sources) if request.context else []

        return AgentResponse(
            execution_id=request.execution_id,
            agent_id=self.agent_id,
            status=ExecutionStatus.COMPLETED,
            result={
                "review": synthesis,
                "objective": request.objective,
                "material_count": len(papers) if isinstance(papers, list) else 1,
            },
            evidence=list(papers) if isinstance(papers, list) else [],
            sources=sources,
            confidence=0.88,
        )
