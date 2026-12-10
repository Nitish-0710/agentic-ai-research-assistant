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


class OpenAlexSearchProvider(AcademicSearchProvider):
    """Keyless OpenAlex Works API search provider."""

    API_URL = "https://api.openalex.org/works"

    def __init__(self, http_client: httpx.AsyncClient | None = None) -> None:
        self._http_client = http_client

    @staticmethod
    def _reconstruct_abstract(inverted_index: dict[str, list[int]] | None) -> str:
        if not isinstance(inverted_index, dict) or not inverted_index:
            return ""
        positions: dict[int, str] = {}
        for word, idxs in inverted_index.items():
            if isinstance(idxs, list):
                for idx in idxs:
                    positions[idx] = word
        return " ".join(positions[i] for i in sorted(positions))

    async def search(
        self, query: str, limit: int = 10, **kwargs: Any
    ) -> AcademicSearchResult:
        if not query or not query.strip():
            return AcademicSearchResult(query=query, total_results=0, papers=[])

        params = {"search": query, "per-page": max(1, min(limit, 50))}
        client = self._http_client or httpx.AsyncClient(timeout=10.0)
        try:
            if self._http_client is None:
                async with client:
                    resp = await client.get(self.API_URL, params=params)
            else:
                resp = await client.get(self.API_URL, params=params)
            resp.raise_for_status()
            data = resp.json()
        except Exception as exc:
            raise AcademicSearchError(f"OpenAlex search failed: {exc}") from exc

        papers: list[AcademicPaper] = []
        for item in data.get("results", []):
            authors = [
                a.get("author", {}).get("display_name", "")
                for a in (item.get("authorships") or [])
                if isinstance(a, dict) and isinstance(a.get("author"), dict)
            ]
            venue = ""
            primary_loc = item.get("primary_location") or {}
            if isinstance(primary_loc, dict) and isinstance(primary_loc.get("source"), dict):
                venue = str(primary_loc["source"].get("display_name") or "")

            papers.append(
                AcademicPaper(
                    paper_id=str(item.get("id", "")),
                    title=str(item.get("display_name") or item.get("title") or ""),
                    abstract=self._reconstruct_abstract(item.get("abstract_inverted_index")),
                    authors=[a for a in authors if a],
                    year=item.get("publication_year"),
                    venue=venue,
                    citation_count=item.get("cited_by_count"),
                    url=str(item.get("id") or ""),
                    external_ids={"DOI": str(item.get("doi") or "")} if item.get("doi") else {},
                )
            )

        return AcademicSearchResult(
            query=query,
            total_results=len(papers),
            papers=papers,
            metadata={"provider": "OpenAlexSearchProvider"},
        )


class ArxivSearchProvider(AcademicSearchProvider):
    """Keyless arXiv Atom API search provider."""

    API_URL = "https://export.arxiv.org/api/query"

    def __init__(self, http_client: httpx.AsyncClient | None = None) -> None:
        self._http_client = http_client

    async def search(
        self, query: str, limit: int = 10, **kwargs: Any
    ) -> AcademicSearchResult:
        import xml.etree.ElementTree as ET

        if not query or not query.strip():
            return AcademicSearchResult(query=query, total_results=0, papers=[])

        params = {
            "search_query": f"all:{query}",
            "start": 0,
            "max_results": max(1, min(limit, 50)),
        }
        client = self._http_client or httpx.AsyncClient(timeout=10.0)
        try:
            if self._http_client is None:
                async with client:
                    resp = await client.get(self.API_URL, params=params)
            else:
                resp = await client.get(self.API_URL, params=params)
            resp.raise_for_status()
            xml_text = resp.text
        except Exception as exc:
            raise AcademicSearchError(f"arXiv search failed: {exc}") from exc

        ns = {"atom": "http://www.w3.org/2005/Atom"}
        root = ET.fromstring(xml_text)
        papers: list[AcademicPaper] = []

        for entry in root.findall("atom:entry", ns):
            paper_id = (entry.findtext("atom:id", default="", namespaces=ns) or "").strip()
            title = " ".join(
                (entry.findtext("atom:title", default="", namespaces=ns) or "").split()
            )
            abstract = " ".join(
                (entry.findtext("atom:summary", default="", namespaces=ns) or "").split()
            )
            published = (entry.findtext("atom:published", default="", namespaces=ns) or "").strip()
            year = int(published[:4]) if len(published) >= 4 and published[:4].isdigit() else None
            authors = [
                (a.findtext("atom:name", default="", namespaces=ns) or "").strip()
                for a in entry.findall("atom:author", ns)
            ]
            papers.append(
                AcademicPaper(
                    paper_id=paper_id,
                    title=title,
                    abstract=abstract,
                    authors=[a for a in authors if a],
                    year=year,
                    venue="arXiv",
                    url=paper_id,
                )
            )

        return AcademicSearchResult(
            query=query,
            total_results=len(papers),
            papers=papers,
            metadata={"provider": "ArxivSearchProvider"},
        )


class CrossRefSearchProvider(AcademicSearchProvider):
    """Keyless CrossRef Works API search provider."""

    API_URL = "https://api.crossref.org/works"

    def __init__(self, http_client: httpx.AsyncClient | None = None) -> None:
        self._http_client = http_client

    async def search(
        self, query: str, limit: int = 10, **kwargs: Any
    ) -> AcademicSearchResult:
        if not query or not query.strip():
            return AcademicSearchResult(query=query, total_results=0, papers=[])

        params = {"query": query, "rows": max(1, min(limit, 50))}
        client = self._http_client or httpx.AsyncClient(timeout=10.0)
        try:
            if self._http_client is None:
                async with client:
                    resp = await client.get(self.API_URL, params=params)
            else:
                resp = await client.get(self.API_URL, params=params)
            resp.raise_for_status()
            data = resp.json()
        except Exception as exc:
            raise AcademicSearchError(f"CrossRef search failed: {exc}") from exc

        items = (data.get("message") or {}).get("items") or []
        papers: list[AcademicPaper] = []
        for item in items:
            titles = item.get("title") or []
            title = str(titles[0]) if titles else ""
            authors = [
                f"{a.get('given', '')} {a.get('family', '')}".strip()
                for a in (item.get("author") or [])
                if isinstance(a, dict)
            ]
            date_parts = ((item.get("published") or {}).get("date-parts") or [[]])[0]
            year = int(date_parts[0]) if date_parts and isinstance(date_parts[0], int) else None
            venues = item.get("container-title") or []
            doi = str(item.get("DOI") or "")
            papers.append(
                AcademicPaper(
                    paper_id=doi or str(item.get("URL") or ""),
                    title=title,
                    abstract=str(item.get("abstract") or ""),
                    authors=[a for a in authors if a],
                    year=year,
                    venue=str(venues[0]) if venues else "",
                    citation_count=item.get("is-referenced-by-count"),
                    url=str(item.get("URL") or ""),
                    external_ids={"DOI": doi} if doi else {},
                )
            )

        return AcademicSearchResult(
            query=query,
            total_results=len(papers),
            papers=papers,
            metadata={"provider": "CrossRefSearchProvider"},
        )


class CompositeAcademicSearchProvider(AcademicSearchProvider):
    """Tries configured live providers in order and falls back cleanly if offline."""

    def __init__(
        self,
        providers: list[AcademicSearchProvider],
        fallback_provider: AcademicSearchProvider | None = None,
    ) -> None:
        self.providers = providers
        self.fallback_provider = fallback_provider

    async def search(
        self, query: str, limit: int = 10, **kwargs: Any
    ) -> AcademicSearchResult:
        collected: list[AcademicPaper] = []
        seen_titles: set[str] = set()
        used_sources: list[str] = []

        for provider in self.providers:
            try:
                res = await provider.search(query=query, limit=limit, **kwargs)
                if res.papers:
                    used_sources.append(provider.__class__.__name__)
                    for paper in res.papers:
                        norm = paper.title.strip().lower()
                        if norm and norm not in seen_titles:
                            seen_titles.add(norm)
                            collected.append(paper)
                        if len(collected) >= limit:
                            break
                if len(collected) >= limit:
                    break
            except Exception as exc:
                logger.warning("Academic search provider %s failed: %s", provider.__class__.__name__, exc)

        if not collected:
            if self.fallback_provider is not None:
                return await self.fallback_provider.search(
                    query=query, limit=limit, **kwargs
                )
            raise AcademicSearchError(
                "All academic search providers failed or returned no results. "
                "Please check your internet connection."
            )

        return AcademicSearchResult(
            query=query,
            total_results=len(collected),
            papers=collected[:limit],
            metadata={"providers": used_sources},
        )
