import asyncio
from unittest.mock import MagicMock, patch
from uuid import uuid4

import numpy as np
import pytest
from app.platform.knowledge.chunker import DocumentChunker
from app.platform.knowledge.domain import (
    DocumentPage,
    NormalizedDocument,
    SupportedDocumentType,
)
from app.platform.knowledge.embedding import EmbeddingEngine, SentenceTransformerEngine
from app.platform.knowledge.exceptions import ChunkingError, EmbeddingError


@pytest.fixture
def sample_normalized_doc() -> NormalizedDocument:
    doc_id = uuid4()
    ws_id = uuid4()

    pages = [
        DocumentPage(
            page_number=1,
            text="Abstract: This paper presents a novel approach to agentic AI research assistants. "
            "We evaluate performance across multiple domain benchmarks.",
            word_count=20,
        ),
        DocumentPage(
            page_number=2,
            text="Methodology: The system architecture comprises a five-layer pattern including presentation, "
            "application, AI orchestration, platform, and external services.",
            word_count=20,
        ),
    ]

    full_text = "\n\n".join(p.text for p in pages)

    return NormalizedDocument(
        document_id=doc_id,
        workspace_id=ws_id,
        relative_path="papers/agent_research.pdf",
        filename="agent_research.pdf",
        extension=".pdf",
        document_type=SupportedDocumentType.PDF,
        full_text=full_text,
        pages=pages,
        total_pages=2,
        word_count=40,
        file_size=1024,
        content_hash="abc123hash",
        metadata={"author": "AI Team"},
    )


def test_deterministic_chunking(sample_normalized_doc: NormalizedDocument) -> None:
    chunker = DocumentChunker(chunk_size=100, chunk_overlap=20)

    chunks1 = chunker.chunk_document(sample_normalized_doc)
    chunks2 = chunker.chunk_document(sample_normalized_doc)

    assert len(chunks1) > 0
    assert len(chunks1) == len(chunks2)

    for c1, c2 in zip(chunks1, chunks2, strict=True):
        assert c1.chunk_id == c2.chunk_id
        assert c1.chunk_index == c2.chunk_index
        assert c1.text == c2.text
        assert c1.page_number == c2.page_number
        assert c1.start_char == c2.start_char
        assert c1.end_char == c2.end_char


def test_chunk_size_and_overlap_boundaries(sample_normalized_doc: NormalizedDocument) -> None:
    chunker = DocumentChunker(chunk_size=80, chunk_overlap=15)
    chunks = chunker.chunk_document(sample_normalized_doc)

    assert len(chunks) > 0
    for idx, chunk in enumerate(chunks):
        assert chunk.chunk_index == idx
        assert len(chunk.text) <= 100  # allow boundary space alignment
        assert chunk.document_id == sample_normalized_doc.document_id
        assert chunk.workspace_id == sample_normalized_doc.workspace_id


def test_page_and_workspace_traceability(sample_normalized_doc: NormalizedDocument) -> None:
    chunker = DocumentChunker(chunk_size=150, chunk_overlap=30)
    chunks = chunker.chunk_document(sample_normalized_doc)

    page1_chunks = [c for c in chunks if c.page_number == 1]
    page2_chunks = [c for c in chunks if c.page_number == 2]

    assert len(page1_chunks) > 0
    assert len(page2_chunks) > 0

    for c in chunks:
        assert c.workspace_id == sample_normalized_doc.workspace_id
        assert c.document_id == sample_normalized_doc.document_id
        assert c.metadata["relative_path"] == "papers/agent_research.pdf"
        assert c.metadata["filename"] == "agent_research.pdf"
        assert c.metadata["content_hash"] == "abc123hash"
        assert c.metadata["author"] == "AI Team"


def test_empty_and_minimal_document_chunking() -> None:
    chunker = DocumentChunker(chunk_size=200, chunk_overlap=50)

    empty_doc = NormalizedDocument(
        document_id=uuid4(),
        workspace_id=uuid4(),
        relative_path="empty.pdf",
        filename="empty.pdf",
        extension=".pdf",
        document_type=SupportedDocumentType.PDF,
        full_text="",
        pages=[],
    )

    chunks = chunker.chunk_document(empty_doc)
    assert len(chunks) == 0

    minimal_doc = NormalizedDocument(
        document_id=uuid4(),
        workspace_id=uuid4(),
        relative_path="short.txt",
        filename="short.txt",
        extension=".pdf",
        document_type=SupportedDocumentType.PDF,
        full_text="Short text",
        pages=[DocumentPage(page_number=1, text="Short text", word_count=2)],
    )

    short_chunks = chunker.chunk_document(minimal_doc)
    assert len(short_chunks) == 1
    assert short_chunks[0].text == "Short text"
    assert short_chunks[0].page_number == 1


def test_chunker_invalid_parameters() -> None:
    with pytest.raises(ChunkingError, match="positive integer"):
        DocumentChunker(chunk_size=0)

    with pytest.raises(ChunkingError, match="non-negative"):
        DocumentChunker(chunk_size=100, chunk_overlap=-5)

    with pytest.raises(ChunkingError, match="less than chunk_size"):
        DocumentChunker(chunk_size=100, chunk_overlap=100)


class DummyEmbeddingEngine(EmbeddingEngine):
    async def embed(self, text: str) -> list[float]:
        if not text:
            return []
        return [0.1, 0.2, 0.3]

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return [[0.1, 0.2, 0.3] for _ in texts]


def test_embedding_engine_interface() -> None:
    engine = DummyEmbeddingEngine()

    vec = asyncio.run(engine.embed("test text"))
    assert isinstance(vec, list)
    assert len(vec) == 3
    assert vec == [0.1, 0.2, 0.3]

    batch = asyncio.run(engine.embed_batch(["text1", "text2"]))
    assert isinstance(batch, list)
    assert len(batch) == 2
    assert batch[0] == [0.1, 0.2, 0.3]


def test_sentence_transformer_engine_mocked() -> None:
    mock_model = MagicMock()
    mock_model.encode.side_effect = lambda texts, convert_to_numpy=True, **_: (
        np.array([0.5, 0.6, 0.7], dtype=np.float32)
        if isinstance(texts, str)
        else np.array([[0.5, 0.6, 0.7], [0.8, 0.9, 1.0]], dtype=np.float32)
    )

    with patch.object(SentenceTransformerEngine, "_get_model", return_value=mock_model):
        engine = SentenceTransformerEngine(model_name="all-MiniLM-L6-v2")

        vec = asyncio.run(engine.embed("sample query"))
        assert isinstance(vec, list)
        assert vec == pytest.approx([0.5, 0.6, 0.7])

        batch = asyncio.run(engine.embed_batch(["t1", "t2"]))
        assert isinstance(batch, list)
        assert len(batch) == 2
        assert batch[0] == pytest.approx([0.5, 0.6, 0.7])
        assert batch[1] == pytest.approx([0.8, 0.9, 1.0])


def test_sentence_transformer_error_handling() -> None:
    with patch(
        "sentence_transformers.SentenceTransformer",
        side_effect=RuntimeError("Model download error"),
    ):
        engine = SentenceTransformerEngine(model_name="invalid-model")

        with pytest.raises(EmbeddingError, match="Failed to load SentenceTransformer model"):
            asyncio.run(engine.embed("test text"))
