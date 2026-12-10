from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import UUID


class SupportedDocumentType(StrEnum):
    """Supported document types for research workspace ingestion per TDD §4.1."""

    PDF = "pdf"
    DOCX = "docx"
    TXT = "txt"
    MD = "md"
    CODE = "code"


class DocumentIngestionStatus(StrEnum):
    """Status of document discovery and ingestion lifecycle."""

    DISCOVERED = "DISCOVERED"
    PENDING = "PENDING"
    INGESTED = "INGESTED"
    ERROR = "ERROR"


class DocumentParsingStatus(StrEnum):
    """Status of document parsing operation."""

    PARSED = "PARSED"
    FAILED = "FAILED"
    PARTIAL = "PARTIAL"


@dataclass
class DocumentPage:
    """Represents page-level text structure extracted from a document (e.g. PDF page)."""

    page_number: int
    text: str
    word_count: int = 0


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


@dataclass
class NormalizedDocument:
    """Normalized document representation produced by parsing research documents.

    Preserves source traceability and page structure for downstream chunking.
    """

    document_id: UUID
    workspace_id: UUID | str | None
    relative_path: str
    filename: str
    extension: str
    document_type: SupportedDocumentType
    full_text: str
    pages: list[DocumentPage] = field(default_factory=list)
    total_pages: int = 0
    word_count: int = 0
    file_size: int = 0
    content_hash: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    parsing_status: DocumentParsingStatus = DocumentParsingStatus.PARSED
    parsed_at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass
class DocumentChunk:
    """Represents a discrete text chunk extracted from a NormalizedDocument.

    Preserves source traceability (document_id, workspace_id, page_number)
    and offset metadata for downstream embedding and semantic retrieval.
    """

    chunk_id: UUID
    document_id: UUID
    workspace_id: UUID | str | None
    text: str
    chunk_index: int
    page_number: int | None = None
    start_char: int = 0
    end_char: int = 0
    word_count: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
