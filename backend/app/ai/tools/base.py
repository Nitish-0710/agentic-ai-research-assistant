from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.ai.tools.contracts import AcademicSearchResult, ToolRequest, ToolResponse


class BaseTool(ABC):
    """Abstract base class for all controlled research tools per TDD §28.2."""

    name: str
    description: str

    @abstractmethod
    async def execute(self, request: ToolRequest) -> ToolResponse:
        """Execute the tool operation asynchronously for a ToolRequest."""
        ...


class AcademicSearchProvider(ABC):
    """Abstract base class for external academic search providers."""

    @abstractmethod
    async def search(
        self, query: str, limit: int = 10, **kwargs: Any
    ) -> AcademicSearchResult:
        """Search academic literature databases for relevant research papers."""
        ...
