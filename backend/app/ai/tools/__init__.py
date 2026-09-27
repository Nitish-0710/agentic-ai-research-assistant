"""AI Layer Controlled Research Tools Package per TDD §28."""

from app.ai.tools.academic_search import (
    AcademicSearchTool,
    MockAcademicSearchProvider,
    SemanticScholarSearchProvider,
)
from app.ai.tools.base import AcademicSearchProvider, BaseTool
from app.ai.tools.contracts import (
    AcademicPaper,
    AcademicSearchResult,
    ToolRequest,
    ToolResponse,
)
from app.ai.tools.exceptions import (
    AcademicSearchError,
    ToolError,
    ToolExecutionError,
    ToolNotFoundError,
    ToolPermissionError,
)
from app.ai.tools.registry import ToolRegistry

__all__ = [
    "AcademicPaper",
    "AcademicSearchError",
    "AcademicSearchProvider",
    "AcademicSearchResult",
    "AcademicSearchTool",
    "BaseTool",
    "MockAcademicSearchProvider",
    "SemanticScholarSearchProvider",
    "ToolError",
    "ToolExecutionError",
    "ToolNotFoundError",
    "ToolPermissionError",
    "ToolRegistry",
    "ToolRequest",
    "ToolResponse",
]
