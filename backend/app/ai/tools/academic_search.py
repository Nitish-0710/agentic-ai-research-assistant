from __future__ import annotations

import logging
from typing import Any

import httpx

from app.ai.tools.base import AcademicSearchProvider, BaseTool
from app.ai.tools.contracts import (
    AcademicPaper,
    AcademicSearchResult,
    ToolRequest,
    ToolResponse,
)
from app.ai.tools.exceptions import AcademicSearchError, ToolExecutionError
from app.core.config import get_settings

logger = logging.getLogger(__name__)


class AcademicSearchTool(BaseTool):
    """Controlled research tool for academic literature search per TDD §28.6."""

    name = "academic_search"
    description = "Searches academic literature databases for relevant research papers."

    def __init__(self, provider: AcademicSearchProvider) -> None:
        self.provider = provider

    async def execute(self, request: ToolRequest) -> ToolResponse:
        """Execute academic search operation for a ToolRequest."""
        query = request.input.get("query", "")
        if not isinstance(query, str) or not query.strip():
            raise ToolExecutionError(
                "Academic search requires a non-empty 'query' string in input."
            )

        limit_raw = request.input.get("limit", 10)
        try:
            limit = int(limit_raw)
        except (ValueError, TypeError):
            limit = 10

        try:
            search_result = await self.provider.search(query=query.strip(), limit=limit)
            return ToolResponse(
                tool_name=self.name,
                success=True,
                result=search_result.to_dict(),
                metadata={"provider": type(self.provider).__name__},
            )
        except AcademicSearchError:
            raise
        except Exception as exc:
            logger.exception("Academic search execution failed", exc_info=exc)
            raise ToolExecutionError(
                f"Academic search tool execution failed: {exc}"
            ) from exc


class MockAcademicSearchProvider(AcademicSearchProvider):
    """Mock/stub academic search provider for automated tests (zero network calls)."""

    def __init__(
        self,
        papers: list[AcademicPaper] | None = None,
        raise_error: Exception | None = None,
    ) -> None:
        self.papers = list(papers) if papers is not None else None
        self.raise_error = raise_error
        self.search_history: list[dict[str, Any]] = []

    async def search(
        self, query: str, limit: int = 10, **kwargs: Any
    ) -> AcademicSearchResult:
        self.search_history.append({"query": query, "limit": limit, "kwargs": kwargs})

        if self.raise_error is not None:
            raise self.raise_error

        if self.papers is None:
            # Generate deterministic sample results for testing
            mock_papers = [
                AcademicPaper(
                    paper_id="mock-p1",
                    title=f"Sample Research Paper on {query}",
                    abstract="This is a mock paper abstract detailing findings.",
                    authors=["Dr. Alice Smith", "Dr. Bob Jones"],
                    year=2024,
                    venue="Journal of Mock Research",
                    citation_count=42,
                    url="https://example.com/mock-p1",
                    external_ids={"DOI": "10.1000/mock.p1"},
                )
            ]
            results = mock_papers[:limit]
        else:
            results = self.papers[:limit]

        return AcademicSearchResult(
            query=query,
            total_results=len(results),
            papers=results,
            metadata={"source": "mock_academic_search_provider"},
        )


class SemanticScholarSearchProvider(AcademicSearchProvider):
    """Semantic Scholar implementation of AcademicSearchProvider.

    Uses Semantic Scholar Graph API (https://api.semanticscholar.org/graph/v1/paper/search)
    behind the academic search tool boundary.
    """

    API_URL = "https://api.semanticscholar.org/graph/v1/paper/search"
    DEFAULT_FIELDS = (
        "paperId,title,abstract,authors,year,venue,citationCount,url,externalIds"
    )

    def __init__(
        self,
        api_key: str | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        settings = get_settings()
        self.api_key = (
            api_key if api_key is not None else settings.semantic_scholar_api_key
        )
        self._http_client = http_client

    async def search(
        self, query: str, limit: int = 10, **kwargs: Any
    ) -> AcademicSearchResult:
        """Execute async HTTP query against Semantic Scholar Graph API."""
        if not query or not query.strip():
            return AcademicSearchResult(query=query, total_results=0, papers=[])

        params: dict[str, Any] = {
            "query": query,
            "limit": max(1, min(limit, 100)),
            "fields": self.DEFAULT_FIELDS,
        }

        headers: dict[str, str] = {}
        if self.api_key and self.api_key.strip():
            headers["x-api-key"] = self.api_key.strip()

        client = self._http_client or httpx.AsyncClient(timeout=10.0)

        try:
            if self._http_client is None:
                async with client:
                    response = await client.get(
                        self.API_URL, params=params, headers=headers
                    )
            else:
                response = await client.get(
                    self.API_URL, params=params, headers=headers
                )

            if response.status_code == 429:
                raise AcademicSearchError(
                    "Semantic Scholar API rate limit exceeded."
                )
            if response.status_code == 401 or response.status_code == 403:
                raise AcademicSearchError(
                    f"Semantic Scholar API authentication failed ({response.status_code}). Check API key."
                )
            if response.status_code >= 400:
                raise AcademicSearchError(
                    f"Semantic Scholar API HTTP error {response.status_code}: {response.text}"
                )

            data = response.json()
        except AcademicSearchError:
            raise
        except Exception as exc:
            logger.exception("Semantic Scholar HTTP request failed", exc_info=exc)
            raise AcademicSearchError(
                f"Semantic Scholar search request failed: {exc}"
            ) from exc

        total = data.get("total", 0)
        raw_papers = data.get("data", [])

        papers: list[AcademicPaper] = []
        for raw in raw_papers:
            authors_data = raw.get("authors") or []
            authors_list = [
                a.get("name", "")
                for a in authors_data
                if isinstance(a, dict) and a.get("name")
            ]

            papers.append(
                AcademicPaper(
                    paper_id=str(raw.get("paperId", "")),
                    title=str(raw.get("title", "")),
                    abstract=str(raw.get("abstract", "") or ""),
                    authors=authors_list,
                    year=raw.get("year"),
                    venue=str(raw.get("venue", "") or ""),
                    citation_count=raw.get("citationCount"),
                    url=str(raw.get("url", "") or ""),
                    external_ids=(
                        dict(raw.get("externalIds", {}))
                        if isinstance(raw.get("externalIds"), dict)
                        else {}
                    ),
                )
            )

        return AcademicSearchResult(
            query=query,
            total_results=total if total else len(papers),
            papers=papers,
            metadata={"provider": "SemanticScholarSearchProvider"},
        )
