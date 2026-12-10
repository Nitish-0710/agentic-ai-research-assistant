"""Shared platform runtime factory for RAG, vector indexing, caching, and memory."""

from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING

from app.core.config import get_settings
from app.platform.context_manager.cache import ContextCache
from app.platform.context_manager.manager import ProjectContextManager
from app.platform.knowledge.embedding import SentenceTransformerEngine
from app.platform.knowledge.vector_store import ChromaVectorStore, KnowledgeIndexer

if TYPE_CHECKING:
    from sqlalchemy.orm import Session


@lru_cache(maxsize=1)
def get_shared_vector_store() -> ChromaVectorStore:
    settings = get_settings()
    return ChromaVectorStore(persist_directory=settings.chroma_persist_directory)


@lru_cache(maxsize=1)
def get_shared_embedding_engine() -> SentenceTransformerEngine:
    return SentenceTransformerEngine()


@lru_cache(maxsize=1)
def get_shared_knowledge_indexer() -> KnowledgeIndexer:
    return KnowledgeIndexer(
        vector_store=get_shared_vector_store(),
        embedding_engine=get_shared_embedding_engine(),
    )


@lru_cache(maxsize=1)
def get_shared_context_cache() -> ContextCache:
    return ContextCache()


def build_project_context_manager(
    session: Session | None = None,
) -> ProjectContextManager:
    """Construct a ProjectContextManager wired to shared ChromaDB/embeddings and request-scoped MemoryService."""
    memory_service = None
    if session is not None:
        from app.platform.memory.service import MemoryService

        memory_service = MemoryService(session=session)

    return ProjectContextManager(
        cache=get_shared_context_cache(),
        indexer=get_shared_knowledge_indexer(),
        embedding_engine=get_shared_embedding_engine(),
        memory_service=memory_service,
    )
