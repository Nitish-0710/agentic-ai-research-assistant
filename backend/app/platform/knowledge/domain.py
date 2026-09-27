from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID


class SupportedDocumentType(StrEnum):
    """Supported document types for research workspace ingestion per TDD §4.1."""

    PDF = "pdf"
    DOCX = "docx"


class DocumentIngestionStatus(StrEnum):
    """Status of document discovery and ingestion lifecycle."""

    DISCOVERED = "DISCOVERED"
    PENDING = "PENDING"
    INGESTED = "INGESTED"
    ERROR = "ERROR"


@dataclass
class DiscoveredDocument:
    """Represents a research document discovered within an authorized workspace.

    Defines the minimum document-ingestion representation required for
    downstream parsing, chunking, and semantic indexing pipelines.
    """

    document_id: UUID
    workspace_id: UUID | str | None
    relative_path: str
    filename: str
    extension: str
    document_type: SupportedDocumentType
    file_size: int
    modified_at: float
    content_hash: str | None = None
    status: DocumentIngestionStatus = DocumentIngestionStatus.DISCOVERED
    discovered_at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass
class DocumentIngestionBatch:
    """Represents a collection of discovered documents prepared for ingestion."""

    workspace_id: UUID | str | None
    documents: list[DiscoveredDocument] = field(default_factory=list)
    total_count: int = 0
    discovered_at: datetime = field(default_factory=lambda: datetime.now(UTC))
