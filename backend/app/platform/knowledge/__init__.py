"""Platform Knowledge package per TDD §4.1 and §39.

Provides document discovery, ingestion metadata representation, document parsing,
chunking, embedding abstractions, vector store indexing, semantic retrieval,
and knowledge foundation capabilities.
"""

from app.platform.knowledge.chunker import DocumentChunker
from app.platform.knowledge.discovery import DocumentDiscoveryService
from app.platform.knowledge.domain import (
    DiscoveredDocument,
    DocumentChunk,
    DocumentIngestionBatch,
    DocumentIngestionStatus,
    DocumentPage,
    DocumentParsingStatus,
    NormalizedDocument,
    SupportedDocumentType,
)
from app.platform.knowledge.embedding import EmbeddingEngine, SentenceTransformerEngine
from app.platform.knowledge.exceptions import (
    ChunkingError,
    DocumentIngestionError,
    DocumentNotFoundError,
    DocumentParsingError,
    EmbeddingError,
    KnowledgeError,
    UnsupportedDocumentTypeError,
    VectorStoreError,
)
from app.platform.knowledge.parser import DocumentParser
from app.platform.knowledge.retrieval import RetrievalResult
from app.platform.knowledge.vector_store import (
    ChromaVectorStore,
    KnowledgeIndexer,
    VectorStore,
)

__all__ = [
    "ChunkingError",
    "ChromaVectorStore",
    "DiscoveredDocument",
    "DocumentChunk",
    "DocumentChunker",
    "DocumentDiscoveryService",
    "DocumentIngestionBatch",
    "DocumentIngestionStatus",
    "DocumentNotFoundError",
    "DocumentPage",
    "DocumentParser",
    "DocumentParsingError",
    "DocumentParsingStatus",
    "EmbeddingEngine",
    "EmbeddingError",
    "KnowledgeError",
    "KnowledgeIndexer",
    "NormalizedDocument",
    "RetrievalResult",
    "SentenceTransformerEngine",
    "SupportedDocumentType",
    "UnsupportedDocumentTypeError",
    "VectorStore",
    "VectorStoreError",
]
