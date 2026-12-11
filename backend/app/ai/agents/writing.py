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
from app.ai.evidence.ledger import build_ledger, render, select_for_prompt
from app.ai.evidence.compose import check_warnings, compose_draft
from app.ai.evidence.verify import Verification, verify
from app.ai.llm.service import get_llm_service

if TYPE_CHECKING:
    from app.ai.llm.service import LLMService

logger = logging.getLogger(__name__)


class WritingAgent(BaseAgent):
    """Specialized agent for producing and improving structured academic writing per TDD §25.5.

    Consumes research context (Phase 6.1 ContextPackage) and/or a paper outline
    (OutlineAgent output) to generate well-structured academic text sections.
    Does NOT orchestrate other agents.
    """

    def __init__(
        self,
        definition: AgentDefinition | None = None,
        llm_service: LLMService | None = None,
    ) -> None:
        def_to_use = definition or AgentDefinition(
            agent_id="writing_agent",
            name="Academic Writing Agent",
            version="1.0.0",
            capabilities=["academic_writing", "paper_drafting", "section_generation"],
            allowed_tools=[],
        )
        super().__init__(definition=def_to_use, llm_service=llm_service)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _extract_outline(self, request: AgentRequest) -> str:
        """Extract outline text from request input or context workflow_results."""
        # Prefer explicit outline provided in request input
        outline = request.input.get("outline") or request.input.get("outline_text")
        if outline:
            return str(outline).strip()

        # Fall back to searching ContextPackage workflow_results for outline output
        if request.context:
            for res in request.context.workflow_results:
                if isinstance(res, dict):
                    result_data = res.get("result", {})
                    if isinstance(result_data, dict) and "outline" in result_data:
                        return str(result_data["outline"]).strip()

        return ""

    def _evidence(self, request: AgentRequest) -> list[dict[str, str]]:
        context = request.context
        if not context:
            return []
        ledger = context.metadata.get("evidence")
        if ledger is None:
            ledger = build_ledger(context.workflow_results, context.documents)
        return select_for_prompt(ledger)

    def _extract_research_context_summary(self, request: AgentRequest) -> str:
        """Build a concise research context string from the attached ContextPackage."""
        parts: list[str] = []

        context = request.context
        if not context:
            return ""

        for res in context.workflow_results:
            if not isinstance(res, dict):
                continue
            agent_id = res.get("agent_id", "")
            result_data = res.get("result", {})
            if not isinstance(result_data, dict):
                continue
            if "review" in result_data:
                parts.append(
                    f"--- Literature Review ({agent_id}) ---\n{result_data['review']}"
                )
            if "gap_analysis" in result_data:
                parts.append(
                    f"--- Research Gap Analysis ({agent_id}) ---\n{result_data['gap_analysis']}"
                )
            if "analysis" in result_data:
                parts.append(
                    f"--- Paper Analysis ({agent_id}) ---\n{result_data['analysis']}"
                )
        # Include explicit context_text from input if provided
        context_text = (
            request.input.get("research_summary")
            or request.input.get("context_text")
            or request.input.get("content")
        )
        if context_text:
            parts.append(f"--- Provided Context ---\n{context_text}")

        return "\n\n".join(parts)


    @staticmethod
    def _evidence_rules(ledger: list[dict[str, str]]) -> str:
        if not ledger:
            return (
                "No evidence has been recorded. Do not add citations, measurements, "
                "results or reference lists."
            )
        return (
            "EVIDENCE (the only facts you may report):\n\n"
            f"{render(ledger)}\n\n"
            "Rules:\n"
            "- After each factual sentence cite its evidence ID in square brackets, "
            f"for example [{ledger[0]['id']}].\n"
            "- Never write a number that is not in the evidence.\n"
            "- Say what a paper did or found only if its text above says so, "
            "reusing its key words. Cite it in the same sentence.\n"
            "- Never say our results agree or compare with a paper.\n"
            "- Never use [1] or (Author, Year), and do not write a reference list.\n"
            "- If the evidence does not cover something, say it is not covered."
        )

    @staticmethod
    async def _write_checked(
        llm: LLMService,
        prompt: str,
        ledger: list[dict[str, str]],
        given_text: str,
    ) -> Verification:
        """Draft, and give the model one chance to repair what fails the check."""
        system_prompt = (
            "You are an academic writer. Report only what the supplied material "
            "supports, in clear formal prose."
        )
        draft = await llm.generate_text(prompt=prompt, system_prompt=system_prompt)
        first = verify(draft, ledger, given_text)
        if first.clean:
            return first

        problems = "\n".join(f"- {fault}" for fault in first.faults)
        retry = await llm.generate_text(
            prompt=f"{prompt}\n\nYour previous draft had these errors:\n{problems}\nWrite it again without them.",
            system_prompt=system_prompt,
        )
        second = verify(retry, ledger, given_text)

        better = second.text and len(second.faults) < len(first.faults)
        return second if better else first

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def execute(self, request: AgentRequest) -> AgentResponse:
        """Generate or improve structured academic writing from research context / outline."""
        self.validate_request(request)
        if request.input.get("team"):
            from app.ai.team import manuscript

            if request.input.get("stage") == "revise":
                return await manuscript.apply_review(self, request)
            return await manuscript.write_paper(self, request)

        topic: str = str(
            request.input.get("topic") or request.objective or ""
        ).strip()
        if not topic:
            return AgentResponse(
                execution_id=request.execution_id,
                agent_id=self.agent_id,
                status=ExecutionStatus.FAILED,
                error="WritingAgent requires a non-empty research topic or objective.",
            )

        section: str | None = request.input.get("section") or None
        mode: str = str(request.input.get("mode", "draft")).lower()
        draft: str = str(request.input.get("draft", "")).strip()

        outline = self._extract_outline(request)
        context_summary = self._extract_research_context_summary(request)[:2000]
        ledger = self._evidence(request)

        # Build prompt
        section_line = f"Target Section: {section}\n" if section else ""

        if mode == "improve" and draft:
            prompt = (
                f"Research Topic: {topic}\n"
                f"{section_line}"
                "Task: Improve and refine the following academic draft for clarity, "
                "precision, and scholarly tone.\n\n"
                f"Draft to Improve:\n{draft}\n\n"
            )
            if outline:
                prompt += f"Paper Outline (for structural reference):\n{outline}\n\n"
            if context_summary:
                prompt += f"Research Context:\n{context_summary}\n\n"
            prompt += (
                "Requirements:\n"
                "- Preserve the author's core argument and findings.\n"
                "- Improve readability, cohesion, and academic rigour.\n"
                "- Use formal scholarly language throughout.\n"
                "- Maintain proper citation placeholders where evidence is referenced.\n"
            )
        else:
            prompt = (
                f"Research Topic: {topic}\n"
                f"{section_line}"
                "Task: Write a comprehensive academic section based on the provided "
                "outline and research context.\n\n"
            )
            if outline:
                prompt += f"Paper Outline:\n{outline}\n\n"
            if context_summary:
                prompt += f"Research Context:\n{context_summary}\n\n"
            prompt += (
                "Requirements:\n"
                "- Use formal academic language and precise terminology.\n"
                "- Integrate evidence and findings from the research context.\n"
                "- Maintain logical structure with clear paragraph transitions.\n"
                "- Cite supporting evidence where applicable (use inline references).\n"
                "- Produce publication-quality scholarly prose.\n"
            )

        prompt += "\n" + self._evidence_rules(ledger)
        given_text = "\n".join(
            str(request.input.get(key) or "")
            for key in ("draft", "research_summary", "context_text", "content")
        ) + f"\n{topic}"

        llm = self.llm_service or get_llm_service()
        try:
            checked = await self._write_checked(llm, prompt, ledger, given_text)
        except Exception as exc:
            logger.exception("WritingAgent LLM call failed", exc_info=exc)
            return AgentResponse(
                execution_id=request.execution_id,
                agent_id=self.agent_id,
                status=ExecutionStatus.FAILED,
                error=f"LLM writing generation failed: {exc}",
            )

        warnings = check_warnings(checked)
        if not ledger:
            warnings.insert(0, "No evidence was recorded, so this draft cites nothing.")
        written_text = compose_draft(
            checked.text, checked.cited, ledger, checked.support, warnings
        )

        sources = list(request.context.sources) if request.context else []
        evidence = list(request.context.documents) if request.context else []

        return AgentResponse(
            execution_id=request.execution_id,
            agent_id=self.agent_id,
            status=ExecutionStatus.COMPLETED,
            result={
                "written_text": written_text,
                # for export: the checked prose alone, and what its IDs refer to
                "body": checked.text,
                "references": [
                    {k: v for k, v in entry.items() if k != "text"}
                    for entry in ledger
                    if entry["id"] in checked.cited
                ],
                "topic": topic,
                "section": section,
                "mode": mode,
                "outline_used": bool(outline),
                "context_used": bool(context_summary or ledger),
                "verification": {
                    "cited": checked.cited,
                    "unknown_citations": checked.unknown_citations,
                    "removed_sentences": checked.removed_sentences,
                    "uncited_figures": checked.uncited_figures,
                    "unsupported_claims": checked.unsupported_claims,
                    "support": checked.support,
                },
            },
            warnings=warnings,
            evidence=evidence,
            sources=sources,
            confidence=0.88,
        )
