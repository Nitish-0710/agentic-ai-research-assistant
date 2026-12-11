from __future__ import annotations

import logging
import re
from typing import TYPE_CHECKING

from app.ai.agents.base_agent import BaseAgent
from app.ai.agents.contracts import (
    AgentDefinition,
    AgentRequest,
    AgentResponse,
    ExecutionStatus,
)
from app.ai.tools.contracts import ToolRequest
from app.ai.tools.exceptions import ToolPermissionError

if TYPE_CHECKING:
    from app.ai.llm.service import LLMService
    from app.ai.tools.registry import ToolRegistry

logger = logging.getLogger(__name__)


_INSTRUCTION = re.compile(
    r"^.*?\b(?:paper|manuscript|survey|article|report|section|literature)\b"
    r"(?:\s+for a paper)?\s*(?:about|on|for|regarding|related to|:)\s*",
    re.IGNORECASE | re.DOTALL,
)
_MAX_QUERY_WORDS = 10


def _strip_instruction(text: str) -> str:
    """Drop the "write a paper about" part of a goal, which is not a topic."""
    return _INSTRUCTION.sub("", text).strip() or text.strip()


class LiteratureSearchAgent(BaseAgent):
    """Specialized research agent for academic literature discovery per TDD §25.4."""

    def __init__(
        self,
        definition: AgentDefinition | None = None,
        llm_service: LLMService | None = None,
        tool_registry: ToolRegistry | None = None,
    ) -> None:
        def_to_use = definition or AgentDefinition(
            agent_id="literature_search_agent",
            name="Literature Search Agent",
            version="1.0.0",
            capabilities=["literature_search", "academic_search"],
            allowed_tools=["academic_search"],
        )
        super().__init__(definition=def_to_use, llm_service=llm_service)
        self.tool_registry = tool_registry

    async def _search_query(self, request: AgentRequest, goal: str) -> str:
        """Academic indexes need a short topic, not the user's whole instruction."""
        fallback = _strip_instruction(goal)
        llm = self.llm_service
        if llm is None or getattr(llm, "provider", "") in {"mock", "stub", "fake", "test"}:
            return fallback

        notes = ""
        for item in request.context.metadata.get("evidence") or [] if request.context else []:
            if item["id"].startswith("F"):
                notes += item["text"][:400] + "\n"
        try:
            reply = await llm.generate_text(
                prompt=(
                    "Give one academic search query of 3 to 8 words naming the research "
                    "topic. Use field terminology, not file names or instructions. "
                    f"Reply with the query only.\n\nRequest: {goal}\n{notes[:1200]}"
                ),
                system_prompt="You write search queries for academic databases.",
            )
        except Exception as exc:
            logger.warning("Could not write a search query: %s", exc)
            return fallback

        lines = [line.strip(" \"'`*.") for line in str(reply).splitlines() if line.strip()]
        query = lines[-1] if lines else ""
        return query if 0 < len(query.split()) <= _MAX_QUERY_WORDS else fallback

    async def execute(self, request: AgentRequest) -> AgentResponse:
        """Execute literature search task via controlled tool layer."""
        self.validate_request(request)

        query = request.input.get("query") or request.objective
        if not query or not str(query).strip():
            return AgentResponse(
                execution_id=request.execution_id,
                agent_id=self.agent_id,
                status=ExecutionStatus.FAILED,
                error="Literature search request requires a non-empty search query or objective.",
            )

        registry = self.tool_registry
        if registry is None:
            return AgentResponse(
                execution_id=request.execution_id,
                agent_id=self.agent_id,
                status=ExecutionStatus.FAILED,
                error="ToolRegistry is required for LiteratureSearchAgent tool execution.",
            )

        from app.ai.evidence.library import read_library

        library = read_library(
            str(request.context.metadata.get("workspace_root") or ""),
            f"{request.input.get('goal') or ''} {query}",
        )
        query = await self._search_query(request, str(query).strip())
        limit = request.input.get("limit", 10)
        tool_req = ToolRequest(
            tool_name="academic_search",
            agent_id=self.agent_id,
            input={"query": str(query).strip(), "limit": limit},
            request_id=request.task_id,
        )

        try:
            tool_resp = await registry.execute_tool(
                request=tool_req,
                allowed_tools=request.allowed_tools,
            )
        except ToolPermissionError as exc:
            return AgentResponse(
                execution_id=request.execution_id,
                agent_id=self.agent_id,
                status=ExecutionStatus.FAILED,
                error=f"Permission denied: {exc.message}",
            )
        except Exception as exc:
            logger.exception("Controlled tool search execution failed", exc_info=exc)
            return AgentResponse(
                execution_id=request.execution_id,
                agent_id=self.agent_id,
                status=ExecutionStatus.FAILED,
                error=f"Controlled tool search failed: {exc}",
            )

        if not tool_resp.success and not library:
            return AgentResponse(
                execution_id=request.execution_id,
                agent_id=self.agent_id,
                status=ExecutionStatus.FAILED,
                error=tool_resp.error or "Academic search tool returned failure.",
            )

        papers = tool_resp.result.get("papers", []) if tool_resp.success else []
        sources = [
            {
                "paper_id": p.get("paper_id"),
                "title": p.get("title"),
                "authors": p.get("authors"),
                "doi": p.get("doi"),
                "url": p.get("url"),
                "venue": p.get("venue"),
                "year": p.get("year"),
            }
            for p in papers
            if isinstance(p, dict)
        ]

        return AgentResponse(
            execution_id=request.execution_id,
            agent_id=self.agent_id,
            status=ExecutionStatus.COMPLETED,
            result={
                "query": query,
                "total_results": tool_resp.result.get("total_results", len(papers)),
                "papers": papers,
                "library": library,
            },
            evidence=papers,
            sources=sources,
            confidence=0.9 if papers else 0.5,
            warnings=[]
            if papers
            else [tool_resp.error or "No academic literature results were found for query."],
        )
