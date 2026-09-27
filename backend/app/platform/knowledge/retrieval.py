from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from uuid import UUID


@dataclass
class RetrievalResult:
    """Structured result from a semantic retrieval query.

    Preserves full source traceability to the originating chunk, document,
    and workspace, along with similarity/distance information from the
    vector store query.
    """

    chunk_id: UUID | str
    document_id: UUID | str
    workspace_id: UUID | str | None
    content: str
    metadata: dict[str, Any] = field(default_factory=dict)
    distance: float | None = None
    vector_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Convert retrieval result to a dictionary representation."""
        return {
            "chunk_id": str(self.chunk_id),
            "document_id": str(self.document_id),
            "workspace_id": str(self.workspace_id) if self.workspace_id is not None else None,
            "content": self.content,
            "metadata": dict(self.metadata),
            "distance": self.distance,
            "vector_id": self.vector_id,
        }
