from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolRequest:
    """Structured request payload for tool execution per TDD §28.3."""

    tool_name: str
    agent_id: str = ""
    input: dict[str, Any] = field(default_factory=dict)
    request_id: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ToolResponse:
    """Structured response payload returned by tool execution per TDD §28.4."""

    tool_name: str
    success: bool = True
    result: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class AcademicPaper:
    """Structured representation of an academic research paper."""

    paper_id: str
    title: str
    abstract: str = ""
    authors: list[str] = field(default_factory=list)
    year: int | None = None
    venue: str = ""
    citation_count: int | None = None
    url: str = ""
    external_ids: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert paper object to dictionary representation."""
        return {
            "paper_id": self.paper_id,
            "title": self.title,
            "abstract": self.abstract,
            "authors": list(self.authors),
            "year": self.year,
            "venue": self.venue,
            "citation_count": self.citation_count,
            "url": self.url,
            "external_ids": dict(self.external_ids),
        }


@dataclass
class AcademicSearchResult:
    """Structured result set returned by academic search providers."""

    query: str
    total_results: int = 0
    papers: list[AcademicPaper] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert search result set to dictionary representation."""
        return {
            "query": self.query,
            "total_results": self.total_results,
            "papers": [p.to_dict() for p in self.papers],
            "metadata": dict(self.metadata),
        }
