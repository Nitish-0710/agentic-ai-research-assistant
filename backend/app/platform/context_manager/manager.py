from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any

from app.platform.context_manager.cache import ContextCache
from app.platform.context_manager.context_builder import ContextBuilder
from app.platform.context_manager.context_selector import ContextSelector
from app.platform.context_manager.contracts import ContextPackage, ContextRequest
from app.platform.knowledge.chunker import DocumentChunker
from app.platform.knowledge.discovery import DocumentDiscoveryService
from app.platform.knowledge.parser import DocumentParser
from app.platform.knowledge.vector_store import KnowledgeIndexer
from app.platform.memory.service import MemoryService
from app.platform.workspace.file_access import ControlledFileAccess

if TYPE_CHECKING:
    from app.ai.workflows.persistence import WorkflowPersistenceService

logger = logging.getLogger(__name__)


class ProjectContextManager:
    """Coordinates workspace contextual knowledge, project/conversational memory,
    persisted workflow results, and context cache per TDD §39, §27, and §48.
    """

    def __init__(
        self,
        cache: ContextCache | None = None,
        builder: ContextBuilder | None = None,
        selector: ContextSelector | None = None,
        indexer: KnowledgeIndexer | None = None,
        embedding_engine: Any | None = None,
        memory_service: MemoryService | None = None,
        workflow_persistence: "WorkflowPersistenceService | None" = None,
        discovery_service: DocumentDiscoveryService | None = None,
        parser: DocumentParser | None = None,
        chunker: DocumentChunker | None = None,
    ) -> None:
        self.cache = cache or ContextCache()
        self.builder = builder or ContextBuilder()
        self.selector = selector or ContextSelector()
        self.indexer = indexer
        self.embedding_engine = embedding_engine
        self.memory_service = memory_service
        self.workflow_persistence = workflow_persistence
        self.discovery_service = discovery_service or DocumentDiscoveryService()
        self.parser = parser or DocumentParser(discovery_service=self.discovery_service)
        self.chunker = chunker or DocumentChunker()

    async def get_context(self, request: ContextRequest) -> ContextPackage:
        """Retrieve contextual knowledge package for an agent task

        per TDD §27.3, §27.4, and §39.7.

        Sources assembled (all workspace-scoped):
          1. Knowledge / vector retrieval (when indexer is present and query is non-empty)
          2. Project Memory  (when memory_service is present)
          3. Conversation Memory  (when memory_service is present AND request.conversation_id is non-empty)
          4. Workflow Results  (when workflow_persistence is present and workflow context is available)
        """
        if not request.workspace_id or not request.workspace_id.strip():
            raise ValueError("workspace_id must be a non-empty string")

        cached = self.cache.get(request)
        if cached is not None:
            return cached

        # ------------------------------------------------------------------ #
        # 1. Knowledge / vector retrieval                                    #
        # ------------------------------------------------------------------ #
        documents: list[Any] = []
        sources: list[Any] = []
        file_paths: set[str] = set()

        if self.indexer is not None and request.query and request.query.strip():
            results = await self.indexer.query(
                query_text=request.query,
                workspace_id=request.workspace_id,
                embedding_engine=self.embedding_engine,
                top_k=request.max_results,
            )
            for res in results:
                documents.append(res.to_dict() if hasattr(res, "to_dict") else res)

                meta = getattr(res, "metadata", {}) or {}
                doc_id = str(getattr(res, "document_id", ""))
                chunk_id = str(getattr(res, "chunk_id", ""))
                file_name = meta.get("file_name") or meta.get("source") or doc_id
                file_path = meta.get("file_path") or meta.get("file_name")

                if file_path and isinstance(file_path, str):
                    file_paths.add(file_path)

                sources.append(
                    {
                        "document_id": doc_id,
                        "chunk_id": chunk_id,
                        "workspace_id": request.workspace_id,
                        "file_name": file_name,
                        "page_number": meta.get("page_number"),
                        "distance": getattr(res, "distance", None),
                        "metadata": meta,
                    }
                )

        # ------------------------------------------------------------------ #
        # 2. Project Memory (workspace-scoped)                               #
        # ------------------------------------------------------------------ #
        memories: list[Any] = []
        if self.memory_service is not None:
            memories = self.memory_service.list_project_memories(
                workspace_id=request.workspace_id,
                limit=request.max_results,
            )

        # ------------------------------------------------------------------ #
        # 3. Conversation Memory                                             #
        # Only fetched when the caller supplies an explicit conversation_id. #
        # Never inferred from task_id, workspace_id, or workflow_id.         #
        # ------------------------------------------------------------------ #
        conversation: list[Any] = []
        if (
            self.memory_service is not None
            and request.conversation_id
            and request.conversation_id.strip()
        ):
            conversation = self.memory_service.get_conversation_history(
                workspace_id=request.workspace_id,
                conversation_id=request.conversation_id,
                limit=request.max_results,
            )

        # ------------------------------------------------------------------ #
        # 4. Workflow Results                                                #
        # ------------------------------------------------------------------ #
        workflow_results: list[Any] = []

        # ------------------------------------------------------------------ #
        # Assemble through ContextBuilder → ContextSelector → cache          #
        # ------------------------------------------------------------------ #
        raw_package = self.builder.build_package(
            request=request,
            documents=documents,
            memories=memories,
            conversation=conversation,
            workflow_results=workflow_results,
            sources=sources,
        )
        selected_package = self.selector.select_context(
            package=raw_package,
            required_sources=request.required_sources,
            max_results=request.max_results,
        )
        self.cache.put(
            request, selected_package, file_paths=file_paths if file_paths else None
        )
        return selected_package

    async def invalidate_memory(self, workspace_id: str) -> None:
        """Invalidate cached context for a workspace when its memory has changed.

        Call this after storing a project memory entry so stale context is not served.
        """
        if not workspace_id or not workspace_id.strip():
            raise ValueError("workspace_id must be a non-empty string")
        self.cache.invalidate_workspace(workspace_id)

    async def invalidate_conversation(
        self, workspace_id: str, conversation_id: str
    ) -> None:
        """Invalidate cached context entries that reference a specific conversation.

        Use after storing a new conversation turn.
        """
        if not workspace_id or not workspace_id.strip():
            raise ValueError("workspace_id must be a non-empty string")
        # The cache key includes conversation_id; invalidating the workspace is the
        # correct coarse-grained invalidation without adding conversation-level
        # tracking to the cache abstraction.
        self.cache.invalidate_workspace(workspace_id)

    async def index_workspace(
        self, workspace_id: str, root_path: str | Path | None = None
    ) -> int:
        """Index supported workspace documents into ChromaDB and invalidate stale cache

        per TDD §39.7 and §48.7.
        """
        if not workspace_id or not workspace_id.strip():
            raise ValueError("workspace_id must be a non-empty string")
        self.cache.invalidate_workspace(workspace_id)

        if root_path is None or self.indexer is None or self.embedding_engine is None:
            return 0

        try:
            file_access = ControlledFileAccess(root_path)
            batch = self.discovery_service.discover_workspace_documents(
                file_access=file_access,
                workspace_id=workspace_id,
            )
            all_chunks = []
            for doc in batch.documents:
                try:
                    parsed = self.parser.parse_document(file_access, doc)
                    chunks = self.chunker.chunk_document(parsed)
                    all_chunks.extend(chunks)
                except Exception as exc:
                    logger.warning(
                        "Skipping document '%s' during workspace indexing: %s",
                        doc.relative_path,
                        exc,
                    )

            if not all_chunks:
                return 0

            return await self.indexer.index_chunks(
                all_chunks, embedding_engine=self.embedding_engine
            )
        except Exception as exc:
            logger.warning(
                "Workspace indexing failed for '%s': %s", workspace_id, exc
            )
            return 0

    async def update_file(
        self,
        workspace_id: str,
        file_path: str,
        root_path: str | Path | None = None,
    ) -> int:
        """Re-index a modified/created file if supported and invalidate affected cache entries

        per TDD §39.7 and §48.6.
        """
        if not workspace_id or not workspace_id.strip():
            raise ValueError("workspace_id must be a non-empty string")
        self.cache.invalidate_file(workspace_id, file_path)

        if (
            root_path is None
            or self.indexer is None
            or self.embedding_engine is None
            or not self.discovery_service.is_supported_document(file_path)
        ):
            return 0

        try:
            file_access = ControlledFileAccess(root_path)
            doc = self.discovery_service.inspect_document(
                file_access=file_access,
                relative_path=file_path,
                workspace_id=workspace_id,
            )
            parsed = self.parser.parse_document(file_access, doc)
            chunks = self.chunker.chunk_document(parsed)
            if not chunks:
                return 0
            return await self.indexer.index_chunks(
                chunks, embedding_engine=self.embedding_engine
            )
        except Exception as exc:
            logger.warning(
                "File indexing failed for '%s' in workspace '%s': %s",
                file_path,
                workspace_id,
                exc,
            )
            return 0

    async def remove_file(self, workspace_id: str, file_path: str) -> None:
        """Handle file removal notification and invalidate affected cache entries

        per TDD §39.7 and §48.6.
        """
        if not workspace_id or not workspace_id.strip():
            raise ValueError("workspace_id must be a non-empty string")
        self.cache.invalidate_file(workspace_id, file_path)
