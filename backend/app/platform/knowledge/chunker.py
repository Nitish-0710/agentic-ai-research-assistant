from __future__ import annotations

from datetime import UTC, datetime
from uuid import NAMESPACE_URL, uuid5

from app.platform.knowledge.domain import DocumentChunk, NormalizedDocument
from app.platform.knowledge.exceptions import ChunkingError


class DocumentChunker:
    """Platform Knowledge service for breaking NormalizedDocument content into

    deterministic chunks for embedding and semantic retrieval.
    """

    def __init__(
        self,
        chunk_size: int = 500,
        chunk_overlap: int = 100,
    ) -> None:
        if chunk_size <= 0:
            raise ChunkingError("chunk_size must be a positive integer")
        if chunk_overlap < 0:
            raise ChunkingError("chunk_overlap must be non-negative")
        if chunk_overlap >= chunk_size:
            raise ChunkingError("chunk_overlap must be strictly less than chunk_size")

        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk_document(self, document: NormalizedDocument) -> list[DocumentChunk]:
        """Split a NormalizedDocument into deterministic DocumentChunk objects."""
        if not document.full_text or not document.full_text.strip():
            return []

        chunks: list[DocumentChunk] = []
        global_chunk_index = 0

        try:
            # If page-level structure is present, chunk per page to preserve page_number
            if document.pages:
                for page in document.pages:
                    if not page.text or not page.text.strip():
                        continue
                    page_chunks = self._chunk_text(
                        text=page.text,
                        document=document,
                        page_number=page.page_number,
                        start_chunk_index=global_chunk_index,
                    )
                    chunks.extend(page_chunks)
                    global_chunk_index += len(page_chunks)
            else:
                chunks = self._chunk_text(
                    text=document.full_text,
                    document=document,
                    page_number=None,
                    start_chunk_index=0,
                )

            return chunks
        except Exception as exc:
            if isinstance(exc, ChunkingError):
                raise
            raise ChunkingError(
                f"Failed to chunk document '{document.relative_path}': {exc}"
            ) from exc

    def _chunk_text(
        self,
        text: str,
        document: NormalizedDocument,
        page_number: int | None,
        start_chunk_index: int,
    ) -> list[DocumentChunk]:
        chunks: list[DocumentChunk] = []
        text_len = len(text)
        if text_len == 0:
            return chunks

        start = 0
        current_index = start_chunk_index

        while start < text_len:
            end = min(start + self.chunk_size, text_len)

            # Attempt to break at whitespace if not at the absolute end of text
            if end < text_len:
                last_space = text.rfind(" ", start, end)
                if last_space > start + (self.chunk_size // 2):
                    end = last_space + 1

            chunk_str = text[start:end].strip()
            if chunk_str:
                seed = f"{document.document_id}:{current_index}:{page_number}:{start}:{end}"
                chunk_id = uuid5(NAMESPACE_URL, seed)

                meta = {
                    "relative_path": document.relative_path,
                    "filename": document.filename,
                    "document_type": str(document.document_type),
                    "content_hash": document.content_hash,
                }
                if document.metadata:
                    meta.update(document.metadata)

                chunks.append(
                    DocumentChunk(
                        chunk_id=chunk_id,
                        document_id=document.document_id,
                        workspace_id=document.workspace_id,
                        text=chunk_str,
                        chunk_index=current_index,
                        page_number=page_number,
                        start_char=start,
                        end_char=end,
                        word_count=len(chunk_str.split()),
                        metadata=meta,
                        created_at=datetime.now(UTC),
                    )
                )
                current_index += 1

            if end >= text_len:
                break

            # Advance start by chunk_size - chunk_overlap
            advance = self.chunk_size - self.chunk_overlap
            start += max(1, advance)

        return chunks
