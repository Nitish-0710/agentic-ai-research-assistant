"""Platform Knowledge package per TDD §4.1 and §39.

Provides document discovery, ingestion metadata representation, document parsing, and knowledge foundation capabilities.
"""

from app.platform.knowledge.discovery import DocumentDiscoveryService
from app.platform.knowledge.domain import (
    DiscoveredDocument,
    DocumentIngestionBatch,
    DocumentIngestionStatus,
    DocumentPage,
    DocumentParsingStatus,
    NormalizedDocument,
    SupportedDocumentType,
)
from app.platform.knowledge.exceptions import (
    DocumentIngestionError,
    DocumentNotFoundError,
    DocumentParsingError,
    KnowledgeError,
    UnsupportedDocumentTypeError,
)
from app.platform.knowledge.parser import DocumentParser

__all__ = [
    "DiscoveredDocument",
    "DocumentDiscoveryService",
    "DocumentIngestionBatch",
    "DocumentIngestionError",
    "DocumentIngestionStatus",
    "DocumentNotFoundError",
    "DocumentPage",
    "DocumentParser",
    "DocumentParsingError",
    "DocumentParsingStatus",
    "KnowledgeError",
    "NormalizedDocument",
    "SupportedDocumentType",
    "UnsupportedDocumentTypeError",
]
