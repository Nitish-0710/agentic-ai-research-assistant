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
