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


class PaperAnalysisAgent(BaseAgent):
    """Specialized research agent for deep paper content analysis per TDD §25.4."""

    def __init__(
        self,
        definition: AgentDefinition | None = None,
        llm_service: LLMService | None = None,
        context_manager: ProjectContextManager | None = None,
    ) -> None:
        def_to_use = definition or AgentDefinition(
            agent_id="paper_analysis_agent",
            name="Paper Analysis Agent",
            version="1.0.0",
            capabilities=["paper_analysis", "content_analysis"],
            allowed_tools=[],
        )
        super().__init__(definition=def_to_use, llm_service=llm_service)
        self.context_manager = context_manager

    async def execute(self, request: AgentRequest) -> AgentResponse:
        """Execute research paper content analysis task."""
        self.validate_request(request)
        if request.input.get("team"):
            from app.ai.team import knowledge

            return await knowledge.analyse_papers(self, request)

        documents = list(request.context.documents) if request.context else []
        if not documents and "documents" in request.input and isinstance(request.input["documents"], list):
            documents = request.input["documents"]

        paper_text = request.input.get("paper_text") or request.input.get("content")
        if not paper_text and documents:
            texts = []
            for doc in documents:
                if isinstance(doc, dict):
                    texts.append(doc.get("content") or doc.get("text") or str(doc))
                else:
                    texts.append(str(doc))
            paper_text = "\n\n".join(texts)

        if not paper_text or not str(paper_text).strip():
            return AgentResponse(
                execution_id=request.execution_id,
                agent_id=self.agent_id,
                status=ExecutionStatus.FAILED,
                error="PaperAnalysisAgent requires paper text or context documents in request.",
            )

        llm = self.llm_service or get_llm_service()
        prompt = (
            f"Objective: {request.objective}\n\n"
            f"Analyze the following research paper text:\n{paper_text}\n\n"
            "Provide a structured analysis including:\n"
            "1. Key Findings & Contributions\n"
            "2. Methodology & Approach\n"
            "3. Limitations & Weaknesses\n"
            "4. Practical Implications"
        )

        try:
            llm_response = await llm.generate_text(
                prompt=prompt,
                system_prompt="You are an expert scientific paper reviewer and analyzer.",
            )
        except Exception as exc:
            logger.exception("Paper analysis LLM generation failed", exc_info=exc)
            return AgentResponse(
                execution_id=request.execution_id,
                agent_id=self.agent_id,
                status=ExecutionStatus.FAILED,
                error=f"LLM paper analysis generation failed: {exc}",
            )

        sources = list(request.context.sources) if request.context else []

        return AgentResponse(
            execution_id=request.execution_id,
            agent_id=self.agent_id,
            status=ExecutionStatus.COMPLETED,
            result={
                "analysis": llm_response,
                "objective": request.objective,
                "document_count": len(documents),
            },
            evidence=documents,
            sources=sources,
            confidence=0.85,
        )
