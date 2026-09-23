from __future__ import annotations

from app.platform.context_manager.cache import ContextCache
from app.platform.context_manager.context_builder import ContextBuilder
from app.platform.context_manager.context_selector import ContextSelector
from app.platform.context_manager.contracts import ContextPackage, ContextRequest


class ProjectContextManager:
    """Coordinates workspace contextual knowledge and context cache

    per TDD §39, §27, and §48.
    """

    def __init__(
        self,
        cache: ContextCache | None = None,
        builder: ContextBuilder | None = None,
        selector: ContextSelector | None = None,
    ) -> None:
        self.cache = cache or ContextCache()
        self.builder = builder or ContextBuilder()
        self.selector = selector or ContextSelector()

    async def get_context(self, request: ContextRequest) -> ContextPackage:
        """Retrieve contextual knowledge package for an agent task

        per TDD §27.3, §27.4, and §39.7.
        """
        if not request.workspace_id or not request.workspace_id.strip():
            raise ValueError("workspace_id must be a non-empty string")

        cached = self.cache.get(request)
        if cached is not None:
            return cached

        raw_package = self.builder.build_package(request)
        selected_package = self.selector.select_context(
            package=raw_package,
            required_sources=request.required_sources,
            max_results=request.max_results,
        )
        self.cache.put(request, selected_package)
        return selected_package

    async def index_workspace(self, workspace_id: str) -> None:
        """Acknowledge workspace indexing and invalidate stale workspace cache

        per TDD §39.7 and §48.7.
        """
        if not workspace_id or not workspace_id.strip():
            raise ValueError("workspace_id must be a non-empty string")
        self.cache.invalidate_workspace(workspace_id)

    async def update_file(self, workspace_id: str, file_path: str) -> None:
        """Handle file update notification and invalidate affected cache entries

        per TDD §39.7 and §48.6.
        """
        if not workspace_id or not workspace_id.strip():
            raise ValueError("workspace_id must be a non-empty string")
        self.cache.invalidate_file(workspace_id, file_path)

    async def remove_file(self, workspace_id: str, file_path: str) -> None:
        """Handle file removal notification and invalidate affected cache entries

        per TDD §39.7 and §48.6.
        """
        if not workspace_id or not workspace_id.strip():
            raise ValueError("workspace_id must be a non-empty string")
        self.cache.invalidate_file(workspace_id, file_path)
