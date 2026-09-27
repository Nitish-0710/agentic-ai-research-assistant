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
from app.ai.tools.contracts import ToolRequest
from app.ai.tools.exceptions import ToolPermissionError

if TYPE_CHECKING:
    from app.ai.llm.service import LLMService
    from app.ai.tools.registry import ToolRegistry

logger = logging.getLogger(__name__)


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

        if not tool_resp.success:
            return AgentResponse(
                execution_id=request.execution_id,
                agent_id=self.agent_id,
                status=ExecutionStatus.FAILED,
                error=tool_resp.error or "Academic search tool returned failure.",
            )

        papers = tool_resp.result.get("papers", [])
        sources = [
            {
                "paper_id": p.get("paper_id"),
                "title": p.get("title"),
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
            },
            evidence=papers,
            sources=sources,
            confidence=0.9 if papers else 0.5,
            warnings=[] if papers else ["No academic literature results were found for query."],
        )
