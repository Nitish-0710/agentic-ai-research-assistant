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
    from app.platform.context_manager.manager import ProjectContextManager

logger = logging.getLogger(__name__)


class OutlineAgent(BaseAgent):
    """Specialized agent for generating structured research paper outlines per TDD §25.4."""

    def __init__(
        self,
        definition: AgentDefinition | None = None,
        llm_service: LLMService | None = None,
        context_manager: ProjectContextManager | None = None,
    ) -> None:
        def_to_use = definition or AgentDefinition(
            agent_id="outline_agent",
            name="Outline Generation Agent",
            version="1.0.0",
            capabilities=["outline_generation", "paper_structuring"],
            allowed_tools=[],
        )
        super().__init__(definition=def_to_use, llm_service=llm_service)
        self.context_manager = context_manager

    def _extract_context_summary(self, request: AgentRequest) -> str:
        """Extract a structured summary of research context for outline generation."""
        summary_parts: list[str] = []

        context = request.context
        if context:
            # 1. Include workflow results (literature reviews, gap analyses, paper analyses)
            for res in context.workflow_results:
                if isinstance(res, dict):
                    agent_id = res.get("agent_id", "")
                    result_data = res.get("result", {})
                    if isinstance(result_data, dict):
                        if "review" in result_data:
                            summary_parts.append(f"--- Literature Review ({agent_id}) ---\n{result_data['review']}")
                        if "gap_analysis" in result_data:
                            summary_parts.append(f"--- Research Gap Analysis ({agent_id}) ---\n{result_data['gap_analysis']}")
                        if "analysis" in result_data:
                            summary_parts.append(f"--- Paper Analysis ({agent_id}) ---\n{result_data['analysis']}")

            # 2. Include document/evidence snippets
            if context.documents:
                doc_texts: list[str] = []
                for doc in context.documents[:10]:
                    if isinstance(doc, dict):
                        text = doc.get("content") or doc.get("snippet") or doc.get("text")
                        if text:
                            doc_texts.append(str(text))
                    else:
                        doc_texts.append(str(doc))
                if doc_texts:
                    summary_parts.append("--- Research Material Snippets ---\n" + "\n\n".join(doc_texts))

        # 3. Fall back to input fields if provided
        input_text = request.input.get("research_summary") or request.input.get("content") or request.input.get("context_text")
        if input_text:
            summary_parts.append(f"--- Provided Research Input ---\n{input_text}")

        return "\n\n".join(summary_parts)

    async def execute(self, request: AgentRequest) -> AgentResponse:
        """Generate a structured research paper outline from research context."""
        self.validate_request(request)
        if request.input.get("team"):
            from app.ai.team import outline

            return await outline.make_outline(self, request)

        topic = request.input.get("topic") or request.objective
        if not topic or not str(topic).strip():
            return AgentResponse(
                execution_id=request.execution_id,
                agent_id=self.agent_id,
                status=ExecutionStatus.FAILED,
                error="OutlineAgent requires a non-empty research topic or objective.",
            )

        context_summary = self._extract_context_summary(request)

        llm = self.llm_service or get_llm_service()
        prompt = (
            f"Research Topic/Objective: {topic}\n\n"
            f"Available Research Context:\n{context_summary if context_summary else 'No prior context provided.'}\n\n"
            "Generate a comprehensive, structured research paper outline containing:\n"
            "1. Title & Abstract Summary\n"
            "2. Introduction & Research Problem\n"
            "3. Literature Review & Related Work\n"
            "4. Methodology & Theoretical Framework\n"
            "5. Experimental Setup & Analysis Plan\n"
            "6. Expected Results & Discussion Points\n"
            "7. Conclusion & Future Directions\n"
            "8. Key References & Source Attribution"
        )

        try:
            outline_text = await llm.generate_text(
                prompt=prompt,
                system_prompt="You are a senior academic strategist and lead research author constructing formal paper outlines.",
            )
        except Exception as exc:
            logger.exception("Outline generation LLM call failed", exc_info=exc)
            return AgentResponse(
                execution_id=request.execution_id,
                agent_id=self.agent_id,
                status=ExecutionStatus.FAILED,
                error=f"LLM outline generation failed: {exc}",
            )

        sources = list(request.context.sources) if request.context else []
        evidence = list(request.context.documents) if request.context else []

        return AgentResponse(
            execution_id=request.execution_id,
            agent_id=self.agent_id,
            status=ExecutionStatus.COMPLETED,
            result={
                "outline": outline_text,
                "topic": topic,
                "context_summary_length": len(context_summary),
            },
            evidence=evidence,
            sources=sources,
            confidence=0.9,
        )
