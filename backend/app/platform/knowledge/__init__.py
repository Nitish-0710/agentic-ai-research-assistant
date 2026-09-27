"""Platform Knowledge package per TDD §4.1 and §39.

Provides document discovery, ingestion metadata representation, and knowledge foundation capabilities.
"""

from app.platform.knowledge.discovery import DocumentDiscoveryService
from app.platform.knowledge.domain import (
    DiscoveredDocument,
    DocumentIngestionBatch,
    DocumentIngestionStatus,
    SupportedDocumentType,
)
from app.platform.knowledge.exceptions import (
    DocumentIngestionError,
    DocumentNotFoundError,
    KnowledgeError,
    UnsupportedDocumentTypeError,
)

__all__ = [
    "DiscoveredDocument",
    "DocumentDiscoveryService",
    "DocumentIngestionBatch",
    "DocumentIngestionError",
    "DocumentIngestionStatus",
    "DocumentNotFoundError",
    "KnowledgeError",
    "SupportedDocumentType",
    "UnsupportedDocumentTypeError",
]
