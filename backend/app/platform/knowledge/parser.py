from __future__ import annotations

import io
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import UUID

import docx
import fitz  # PyMuPDF

from app.platform.knowledge.discovery import DocumentDiscoveryService
from app.platform.knowledge.domain import (
    DiscoveredDocument,
    DocumentPage,
    DocumentParsingStatus,
    NormalizedDocument,
    SupportedDocumentType,
)
from app.platform.knowledge.exceptions import (
    DocumentNotFoundError,
    DocumentParsingError,
    UnsupportedDocumentTypeError,
)
from app.platform.workspace.file_access import ControlledFileAccess
from app.platform.workspace.validation import PathTraversalError


class DocumentParser:
    """Platform Knowledge capability service for parsing PDF and DOCX research documents

    and producing normalized document representations for downstream chunking.
    """

    def __init__(self, discovery_service: DocumentDiscoveryService | None = None) -> None:
        self.discovery_service = discovery_service or DocumentDiscoveryService()

    def parse_document(
        self,
        file_access: ControlledFileAccess,
        document: DiscoveredDocument,
    ) -> NormalizedDocument:
        """Parse an already-discovered research document using ControlledFileAccess."""
        if not file_access.is_safe_path(document.relative_path):
            raise PathTraversalError(
                f"Path '{document.relative_path}' escapes authorized workspace root"
            )

        if not file_access.exists(document.relative_path):
            raise DocumentNotFoundError(
                f"Document not found at path '{document.relative_path}'"
            )

        try:
            raw_bytes = file_access.read_bytes(document.relative_path)
        except Exception as exc:
            raise DocumentParsingError(
                f"Failed to read document bytes for '{document.relative_path}': {exc}"
            ) from exc

        if document.document_type == SupportedDocumentType.PDF:
            return self._parse_pdf(raw_bytes, document)
        elif document.document_type == SupportedDocumentType.DOCX:
            return self._parse_docx(raw_bytes, document)
        elif document.document_type in {
            SupportedDocumentType.TXT,
            SupportedDocumentType.MD,
            SupportedDocumentType.CODE,
        }:
            return self._parse_text(raw_bytes, document)
        else:
            raise UnsupportedDocumentTypeError(
                f"Unsupported document type '{document.document_type}' for '{document.relative_path}'"
            )

    def parse_file(
        self,
        file_access: ControlledFileAccess,
        relative_path: str | Path,
        workspace_id: UUID | str | None = None,
    ) -> NormalizedDocument:
        """Inspect and parse a document file from relative path inside workspace."""
        discovered = self.discovery_service.inspect_document(
            file_access=file_access,
            relative_path=relative_path,
            workspace_id=workspace_id,
        )
        return self.parse_document(file_access, discovered)

    def _parse_pdf(self, raw_bytes: bytes, document: DiscoveredDocument) -> NormalizedDocument:
        """Extract text page-by-page from PDF using PyMuPDF (fitz)."""
        try:
            pdf_doc = fitz.open(stream=raw_bytes, filetype="pdf")
        except Exception as exc:
            raise DocumentParsingError(
                f"Corrupt or unreadable PDF document '{document.relative_path}': {exc}"
            ) from exc

        try:
            pages: list[DocumentPage] = []
            extracted_texts: list[str] = []
            metadata: dict[str, Any] = {}

            if hasattr(pdf_doc, "metadata") and pdf_doc.metadata:
                metadata = {
                    k: str(v)
                    for k, v in pdf_doc.metadata.items()
                    if v and k in ("title", "author", "subject", "keywords", "creator", "producer")
                }

            total_pages = len(pdf_doc)
            for page_idx in range(total_pages):
                page = pdf_doc.load_page(page_idx)
                text = page.get_text("text") or ""
                clean_text = text.strip()
                page_words = len(clean_text.split()) if clean_text else 0

                pages.append(
                    DocumentPage(
                        page_number=page_idx + 1,
                        text=clean_text,
                        word_count=page_words,
                    )
                )
                if clean_text:
                    extracted_texts.append(clean_text)

            pdf_doc.close()

            full_text = "\n\n".join(extracted_texts)
            total_words = sum(p.word_count for p in pages)

            return NormalizedDocument(
                document_id=document.document_id,
                workspace_id=document.workspace_id,
                relative_path=document.relative_path,
                filename=document.filename,
                extension=document.extension,
                document_type=SupportedDocumentType.PDF,
                full_text=full_text,
                pages=pages,
                total_pages=total_pages,
                word_count=total_words,
                file_size=document.file_size,
                content_hash=document.content_hash,
                metadata=metadata,
                parsing_status=DocumentParsingStatus.PARSED,
                parsed_at=datetime.now(UTC),
            )
        except DocumentParsingError:
            raise
        except Exception as exc:
            raise DocumentParsingError(
                f"Error parsing PDF document '{document.relative_path}': {exc}"
            ) from exc

    def _parse_docx(self, raw_bytes: bytes, document: DiscoveredDocument) -> NormalizedDocument:
        """Extract text from DOCX using python-docx."""
        try:
            stream = io.BytesIO(raw_bytes)
            docx_doc = docx.Document(stream)
        except Exception as exc:
            raise DocumentParsingError(
                f"Corrupt or unreadable DOCX document '{document.relative_path}': {exc}"
            ) from exc

        try:
            paragraphs: list[str] = []
            for p in docx_doc.paragraphs:
                text = p.text.strip()
                if text:
                    paragraphs.append(text)

            for table in docx_doc.tables:
                for row in table.rows:
                    row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                    if row_text:
                        paragraphs.append(row_text)

            full_text = "\n\n".join(paragraphs)
            word_count = len(full_text.split()) if full_text else 0

            pages = [
                DocumentPage(
                    page_number=1,
                    text=full_text,
                    word_count=word_count,
                )
            ] if full_text else []

            metadata: dict[str, Any] = {}
            if hasattr(docx_doc, "core_properties"):
                props = docx_doc.core_properties
                if getattr(props, "title", None):
                    metadata["title"] = str(props.title)
                if getattr(props, "author", None):
                    metadata["author"] = str(props.author)

            return NormalizedDocument(
                document_id=document.document_id,
                workspace_id=document.workspace_id,
                relative_path=document.relative_path,
                filename=document.filename,
                extension=document.extension,
                document_type=SupportedDocumentType.DOCX,
                full_text=full_text,
                pages=pages,
                total_pages=len(pages),
                word_count=word_count,
                file_size=document.file_size,
                content_hash=document.content_hash,
                metadata=metadata,
                parsing_status=DocumentParsingStatus.PARSED,
                parsed_at=datetime.now(UTC),
            )
        except DocumentParsingError:
            raise
        except Exception as exc:
            raise DocumentParsingError(
                f"Error parsing DOCX document '{document.relative_path}': {exc}"
            ) from exc

    def _parse_text(
        self, raw_bytes: bytes, document: DiscoveredDocument
    ) -> NormalizedDocument:
        """Decode and normalize plain-text (.txt) or Markdown (.md) documents."""
        try:
            full_text = raw_bytes.decode("utf-8", errors="replace").strip()
            word_count = len(full_text.split()) if full_text else 0
            pages = (
                [
                    DocumentPage(
                        page_number=1,
                        text=full_text,
                        word_count=word_count,
                    )
                ]
                if full_text
                else []
            )
            return NormalizedDocument(
                document_id=document.document_id,
                workspace_id=document.workspace_id,
                relative_path=document.relative_path,
                filename=document.filename,
                extension=document.extension,
                document_type=document.document_type,
                full_text=full_text,
                pages=pages,
                total_pages=len(pages),
                word_count=word_count,
                file_size=document.file_size,
                content_hash=document.content_hash,
                metadata={"format": document.document_type.value},
                parsing_status=DocumentParsingStatus.PARSED,
                parsed_at=datetime.now(UTC),
            )
        except Exception as exc:
            raise DocumentParsingError(
                f"Error parsing text document '{document.relative_path}': {exc}"
            ) from exc
