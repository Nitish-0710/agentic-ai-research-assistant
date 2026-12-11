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


class ResearchGapAgent(BaseAgent):
    """Specialized research agent for identifying and structuring research gaps per TDD §25.4."""

    def __init__(
        self,
        definition: AgentDefinition | None = None,
        llm_service: LLMService | None = None,
        context_manager: ProjectContextManager | None = None,
    ) -> None:
        def_to_use = definition or AgentDefinition(
            agent_id="research_gap_agent",
            name="Research Gap Agent",
            version="1.0.0",
            capabilities=["research_gap_analysis", "gap_identification"],
            allowed_tools=[],
        )
        super().__init__(definition=def_to_use, llm_service=llm_service)
        self.context_manager = context_manager

    async def execute(self, request: AgentRequest) -> AgentResponse:
        """Execute research gap discovery and analysis task."""
        self.validate_request(request)
        if request.input.get("team"):
            from app.ai.team import knowledge

            return await knowledge.find_gaps(self, request)

        context_docs = request.context.documents if request.context else []
        literature_data = request.input.get("literature_data") or request.input.get("content") or context_docs

        if isinstance(literature_data, list):
            lines = []
            for item in literature_data:
                if isinstance(item, dict):
                    lines.append(f"{item.get('title', '')}: {item.get('abstract', '') or item.get('content', '')}")
                else:
                    lines.append(str(item))
            materials_text = "\n".join(lines)
        else:
            materials_text = str(literature_data)

        if not materials_text or not materials_text.strip():
            return AgentResponse(
                execution_id=request.execution_id,
                agent_id=self.agent_id,
                status=ExecutionStatus.FAILED,
                error="ResearchGapAgent requires literature material or context documents to analyze research gaps.",
            )

        llm = self.llm_service or get_llm_service()
        prompt = (
            f"Objective: {request.objective}\n\n"
            f"Analyze the following research literature to identify unaddressed research gaps:\n{materials_text}\n\n"
            "Identify and structure:\n"
            "1. Unaddressed Research Questions & Contradictions\n"
            "2. Methodological & Technical Gaps\n"
            "3. Empirical Data / Dataset Limitations\n"
            "4. Promising High-Impact Future Directions"
        )

        try:
            gap_analysis = await llm.generate_text(
                prompt=prompt,
                system_prompt="You are a strategic research advisor evaluating state-of-the-art literature to discover research gaps.",
            )
        except Exception as exc:
            logger.exception("Research gap LLM generation failed", exc_info=exc)
            return AgentResponse(
                execution_id=request.execution_id,
                agent_id=self.agent_id,
                status=ExecutionStatus.FAILED,
                error=f"LLM research gap analysis generation failed: {exc}",
            )

        sources = list(request.context.sources) if request.context else []

        return AgentResponse(
            execution_id=request.execution_id,
            agent_id=self.agent_id,
            status=ExecutionStatus.COMPLETED,
            result={
                "gap_analysis": gap_analysis,
                "objective": request.objective,
            },
            evidence=list(context_docs),
            sources=sources,
            confidence=0.85,
        )
