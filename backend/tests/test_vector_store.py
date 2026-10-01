"""Tests for ChromaDB indexing and semantic retrieval — Phase 4 Subtask 4.

All tests use an isolated temporary ChromaDB directory so they never touch
the project's real persistent vector store.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid4

import pytest
from app.platform.knowledge.domain import DocumentChunk
from app.platform.knowledge.exceptions import VectorStoreError
from app.platform.knowledge.retrieval import RetrievalResult
from app.platform.knowledge.vector_store import (
    ChromaVectorStore,
    KnowledgeIndexer,
    VectorStore,
)

# ---------------------------------------------------------------------------
# Helpers / fixtures
# ---------------------------------------------------------------------------


def _make_chunk(
    workspace_id: UUID | str,
    document_id: UUID | None = None,
    text: str = "sample chunk text about machine learning",
    chunk_index: int = 0,
    page_number: int = 1,
) -> DocumentChunk:
    return DocumentChunk(
        chunk_id=uuid4(),
        document_id=document_id or uuid4(),
        workspace_id=workspace_id,
        text=text,
        chunk_index=chunk_index,
        page_number=page_number,
        start_char=0,
        end_char=len(text),
        word_count=len(text.split()),
        metadata={"filename": "paper.pdf", "relative_path": "papers/paper.pdf"},
    )


def _fake_embedding(dim: int = 8) -> list[float]:
    """Return a normalised unit vector of given dimension for deterministic tests."""
    val = 1.0 / (dim**0.5)
    return [val] * dim


@pytest.fixture
def chroma_store(tmp_path: Path) -> ChromaVectorStore:
    """Fresh ChromaVectorStore backed by a temp directory."""
    return ChromaVectorStore(persist_directory=tmp_path / "chroma_test")


@pytest.fixture
def ws_id() -> UUID:
    return uuid4()


# ---------------------------------------------------------------------------
# 1. Initialisation / persistence
# ---------------------------------------------------------------------------


def test_chroma_store_creates_client_lazily(chroma_store: ChromaVectorStore) -> None:
    assert chroma_store._client is None
    # Accessing the client via a public operation forces initialisation
    n = chroma_store.count(workspace_id=str(uuid4()))
    assert n == 0
    assert chroma_store._client is not None


def test_chroma_store_persists_across_instances(tmp_path: Path, ws_id: UUID) -> None:
    store1 = ChromaVectorStore(persist_directory=tmp_path / "persist_test")
    chunk = _make_chunk(ws_id, text="persistent chunk content")
    embedding = _fake_embedding()
    store1.add_chunks([chunk], [embedding])
    assert store1.count(ws_id) == 1

    # Re-open the same directory — the indexed chunk should still be there
    store2 = ChromaVectorStore(persist_directory=tmp_path / "persist_test")
    assert store2.count(ws_id) == 1


# ---------------------------------------------------------------------------
# 2. Storing chunks and embeddings
# ---------------------------------------------------------------------------


def test_add_single_chunk(chroma_store: ChromaVectorStore, ws_id: UUID) -> None:
    chunk = _make_chunk(ws_id)
    embedding = _fake_embedding()
    chroma_store.add_chunks([chunk], [embedding])
    assert chroma_store.count(ws_id) == 1


def test_add_multiple_chunks(chroma_store: ChromaVectorStore, ws_id: UUID) -> None:
    doc_id = uuid4()
    chunks = [
        _make_chunk(ws_id, doc_id, text=f"chunk text {i}", chunk_index=i)
        for i in range(5)
    ]
    embeddings = [_fake_embedding() for _ in chunks]
    chroma_store.add_chunks(chunks, embeddings)
    assert chroma_store.count(ws_id) == 5


def test_add_chunks_length_mismatch_raises(
    chroma_store: ChromaVectorStore, ws_id: UUID
) -> None:
    chunk = _make_chunk(ws_id)
    with pytest.raises(VectorStoreError, match="length mismatch"):
        chroma_store.add_chunks([chunk], [])


def test_add_empty_chunks_is_noop(chroma_store: ChromaVectorStore, ws_id: UUID) -> None:
    chroma_store.add_chunks([], [])
    assert chroma_store.count(ws_id) == 0


# ---------------------------------------------------------------------------
# 3. Metadata preservation
# ---------------------------------------------------------------------------


def test_metadata_preserved_after_indexing(
    chroma_store: ChromaVectorStore, ws_id: UUID
) -> None:
    doc_id = uuid4()
    chunk = _make_chunk(ws_id, doc_id, text="neural networks overview")
    embedding = _fake_embedding()
    chroma_store.add_chunks([chunk], [embedding])

    results = chroma_store.query(
        query_embedding=_fake_embedding(),
        workspace_id=ws_id,
        top_k=1,
    )

    assert len(results) == 1
    r = results[0]
    assert r.metadata["chunk_id"] == str(chunk.chunk_id)
    assert r.metadata["document_id"] == str(doc_id)
    assert r.metadata["workspace_id"] == str(ws_id)
    assert r.metadata["filename"] == "paper.pdf"
    assert r.metadata["relative_path"] == "papers/paper.pdf"
    assert r.metadata["page_number"] == chunk.page_number


# ---------------------------------------------------------------------------
# 4. Workspace isolation
# ---------------------------------------------------------------------------


def test_workspace_isolation(chroma_store: ChromaVectorStore) -> None:
    ws_a = uuid4()
    ws_b = uuid4()

    chunk_a = _make_chunk(ws_a, text="workspace A content")
    chunk_b = _make_chunk(ws_b, text="workspace B content")
    emb = _fake_embedding()

    chroma_store.add_chunks([chunk_a], [emb])
    chroma_store.add_chunks([chunk_b], [emb])

    assert chroma_store.count(ws_a) == 1
    assert chroma_store.count(ws_b) == 1

    # Query workspace A — must not return workspace B results
    results_a = chroma_store.query(_fake_embedding(), ws_a, top_k=10)
    for r in results_a:
        assert r.metadata.get("workspace_id") == str(ws_a)

    # Query workspace B — must not return workspace A results
    results_b = chroma_store.query(_fake_embedding(), ws_b, top_k=10)
    for r in results_b:
        assert r.metadata.get("workspace_id") == str(ws_b)


# ---------------------------------------------------------------------------
# 5. Upsert behaviour
# ---------------------------------------------------------------------------


def test_upsert_replaces_existing_chunk(
    chroma_store: ChromaVectorStore, ws_id: UUID
) -> None:
    chunk = _make_chunk(ws_id, text="original text")
    emb1 = _fake_embedding()
    chroma_store.add_chunks([chunk], [emb1])
    assert chroma_store.count(ws_id) == 1

    # Upsert the same chunk_id with updated text
    updated_chunk = DocumentChunk(
        chunk_id=chunk.chunk_id,
        document_id=chunk.document_id,
        workspace_id=chunk.workspace_id,
        text="updated text content",
        chunk_index=chunk.chunk_index,
        page_number=chunk.page_number,
        metadata=chunk.metadata,
    )
    chroma_store.add_chunks([updated_chunk], [_fake_embedding()])
    # Count must remain 1 (upserted, not duplicated)
    assert chroma_store.count(ws_id) == 1


# ---------------------------------------------------------------------------
# 6. Deletion
# ---------------------------------------------------------------------------


def test_delete_document_removes_all_chunks(
    chroma_store: ChromaVectorStore, ws_id: UUID
) -> None:
    doc_id = uuid4()
    chunks = [
        _make_chunk(ws_id, doc_id, text=f"doc chunk {i}", chunk_index=i)
        for i in range(3)
    ]
    embeddings = [_fake_embedding() for _ in chunks]
    chroma_store.add_chunks(chunks, embeddings)
    assert chroma_store.count(ws_id) == 3

    deleted = chroma_store.delete_document(doc_id, ws_id)
    assert deleted == 3
    assert chroma_store.count(ws_id) == 0


def test_delete_chunk_removes_single_entry(
    chroma_store: ChromaVectorStore, ws_id: UUID
) -> None:
    doc_id = uuid4()
    chunks = [
        _make_chunk(ws_id, doc_id, text=f"chunk {i}", chunk_index=i) for i in range(2)
    ]
    embeddings = [_fake_embedding() for _ in chunks]
    chroma_store.add_chunks(chunks, embeddings)
    assert chroma_store.count(ws_id) == 2

    removed = chroma_store.delete_chunk(chunks[0].chunk_id, ws_id)
    assert removed is True
    assert chroma_store.count(ws_id) == 1


def test_delete_nonexistent_document_returns_zero(
    chroma_store: ChromaVectorStore, ws_id: UUID
) -> None:
    deleted = chroma_store.delete_document(uuid4(), ws_id)
    assert deleted == 0


# ---------------------------------------------------------------------------
# 7. Semantic retrieval
# ---------------------------------------------------------------------------


def test_query_returns_results_in_order(
    chroma_store: ChromaVectorStore, ws_id: UUID
) -> None:
    chunks = [
        _make_chunk(ws_id, text="deep learning neural networks", chunk_index=0),
        _make_chunk(ws_id, text="medieval history castles", chunk_index=1),
    ]
    embeddings = [_fake_embedding() for _ in chunks]
    chroma_store.add_chunks(chunks, embeddings)

    results = chroma_store.query(_fake_embedding(), ws_id, top_k=2)
    assert len(results) == 2
    for r in results:
        assert isinstance(r, RetrievalResult)
        assert r.content != ""
        assert r.chunk_id != ""
        assert r.document_id != ""
        assert r.workspace_id == str(ws_id)


def test_query_top_k_limits_results(
    chroma_store: ChromaVectorStore, ws_id: UUID
) -> None:
    doc_id = uuid4()
    chunks = [
        _make_chunk(ws_id, doc_id, text=f"research text {i}", chunk_index=i)
        for i in range(10)
    ]
    embeddings = [_fake_embedding() for _ in chunks]
    chroma_store.add_chunks(chunks, embeddings)

    results = chroma_store.query(_fake_embedding(), ws_id, top_k=3)
    assert len(results) <= 3


def test_query_empty_workspace_returns_empty(chroma_store: ChromaVectorStore) -> None:
    results = chroma_store.query(_fake_embedding(), uuid4(), top_k=5)
    assert results == []


def test_query_empty_embedding_returns_empty(
    chroma_store: ChromaVectorStore, ws_id: UUID
) -> None:
    chunk = _make_chunk(ws_id)
    chroma_store.add_chunks([chunk], [_fake_embedding()])
    results = chroma_store.query([], ws_id, top_k=5)
    assert results == []


# ---------------------------------------------------------------------------
# 8. Retrieval result traceability
# ---------------------------------------------------------------------------


def test_retrieval_result_traceability_fields(
    chroma_store: ChromaVectorStore, ws_id: UUID
) -> None:
    doc_id = uuid4()
    chunk = _make_chunk(ws_id, doc_id, text="traceable content for retrieval")
    chroma_store.add_chunks([chunk], [_fake_embedding()])

    results = chroma_store.query(_fake_embedding(), ws_id, top_k=1)
    assert len(results) == 1
    r = results[0]

    assert str(chunk.chunk_id) in (r.chunk_id, r.vector_id)
    assert r.document_id == str(doc_id)
    assert r.workspace_id == str(ws_id)
    assert r.content == chunk.text
    assert r.distance is not None


# ---------------------------------------------------------------------------
# 9. KnowledgeIndexer (embedding + indexing integration)
# ---------------------------------------------------------------------------


def test_knowledge_indexer_index_and_query() -> None:
    """KnowledgeIndexer connects EmbeddingEngine (mocked) + VectorStore."""

    class MockVectorStore(VectorStore):
        def __init__(self) -> None:
            self._chunks: list[DocumentChunk] = []
            self._embeddings: list[list[float]] = []

        def add_chunks(
            self, chunks: list[DocumentChunk], embeddings: list[list[float]]
        ) -> None:
            self._chunks.extend(chunks)
            self._embeddings.extend(embeddings)

        def query(
            self, query_embedding: list[float], workspace_id: UUID | str, top_k: int = 5
        ) -> list[RetrievalResult]:
            ws = str(workspace_id)
            return [
                RetrievalResult(
                    chunk_id=str(c.chunk_id),
                    document_id=str(c.document_id),
                    workspace_id=ws,
                    content=c.text,
                    distance=0.1,
                    vector_id=str(c.chunk_id),
                )
                for c in self._chunks[:top_k]
                if str(c.workspace_id) == ws
            ]

        def delete_document(
            self, document_id: UUID | str, workspace_id: UUID | str
        ) -> int:
            before = len(self._chunks)
            self._chunks = [
                c for c in self._chunks if str(c.document_id) != str(document_id)
            ]
            return before - len(self._chunks)

        def delete_chunk(self, chunk_id: UUID | str, workspace_id: UUID | str) -> bool:
            before = len(self._chunks)
            self._chunks = [c for c in self._chunks if str(c.chunk_id) != str(chunk_id)]
            return len(self._chunks) < before

        def count(self, workspace_id: UUID | str) -> int:
            return sum(
                1 for c in self._chunks if str(c.workspace_id) == str(workspace_id)
            )

        def delete_workspace(self, workspace_id: UUID | str) -> bool:
            ws = str(workspace_id)
            before = len(self._chunks)
            self._chunks = [
                c for c in self._chunks if str(c.workspace_id) != ws
            ]
            return len(self._chunks) < before

    ws_id = uuid4()
    store = MockVectorStore()
    indexer = KnowledgeIndexer(vector_store=store)

    mock_engine = MagicMock()
    mock_engine.embed_batch = AsyncMock(return_value=[[0.1] * 8, [0.2] * 8])
    mock_engine.embed = AsyncMock(return_value=[0.1] * 8)

    chunks = [
        _make_chunk(ws_id, text="AI research paper", chunk_index=0),
        _make_chunk(ws_id, text="quantum computing findings", chunk_index=1),
    ]

    indexed = asyncio.run(indexer.index_chunks(chunks, mock_engine))
    assert indexed == 2
    assert indexer.count(ws_id) == 2

    results = asyncio.run(indexer.query("AI research", ws_id, mock_engine, top_k=5))
    assert len(results) == 2
    assert all(isinstance(r, RetrievalResult) for r in results)


def test_knowledge_indexer_remove_document() -> None:
    ws_id = uuid4()
    doc_id = uuid4()

    store = MagicMock(spec=VectorStore)
    store.delete_document.return_value = 3

    indexer = KnowledgeIndexer(vector_store=store)

    removed = indexer.remove_document(doc_id, ws_id)

    assert removed == 3
    store.delete_document.assert_called_once_with(doc_id, ws_id)
