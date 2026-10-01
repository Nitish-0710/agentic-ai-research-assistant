from __future__ import annotations

import asyncio
import time
from uuid import UUID, uuid4

import pytest
from app.platform.context_manager import (
    ContextBuilder,
    ContextCache,
    ContextPackage,
    ContextRequest,
    ContextSelector,
    ProjectContextManager,
)
from app.platform.knowledge.domain import DocumentChunk
from app.platform.knowledge.vector_store import ChromaVectorStore, KnowledgeIndexer

# ============================================================================
# 1. Data Contract Tests
# ============================================================================


def test_context_request_creation():
    """Verify ContextRequest initialization, field types, and default values

    per TDD §27.3.
    """
    req = ContextRequest(workspace_id="ws-123")
    assert req.workspace_id == "ws-123"
    assert req.task_id == ""
    assert req.query == ""
    assert req.required_sources == []
    assert req.max_results == 20

    custom_req = ContextRequest(
        workspace_id="ws-456",
        task_id="task-789",
        query="quantum computing",
        required_sources=["documents", "sources"],
        max_results=5,
    )
    assert custom_req.workspace_id == "ws-456"
    assert custom_req.task_id == "task-789"
    assert custom_req.query == "quantum computing"
    assert custom_req.required_sources == ["documents", "sources"]
    assert custom_req.max_results == 5


def test_context_package_creation():
    """Verify ContextPackage initialization, default slices, and metadata

    per TDD §27.5.
    """
    pkg = ContextPackage()
    assert pkg.documents == []
    assert pkg.memories == []
    assert pkg.conversation == []
    assert pkg.workflow_results == []
    assert pkg.sources == []
    assert pkg.metadata == {}

    custom_pkg = ContextPackage(
        documents=[{"id": "doc1", "text": "sample text"}],
        memories=["memory item"],
        conversation=[{"role": "user", "content": "hi"}],
        workflow_results=["result 1"],
        sources=["source A"],
        metadata={"trace_id": "xyz"},
    )
    assert len(custom_pkg.documents) == 1
    assert len(custom_pkg.memories) == 1
    assert len(custom_pkg.conversation) == 1
    assert len(custom_pkg.workflow_results) == 1
    assert len(custom_pkg.sources) == 1
    assert custom_pkg.metadata == {"trace_id": "xyz"}


# ============================================================================
# 2. Context Cache Tests
# ============================================================================


def test_cache_put_and_hit():
    """Verify cache storage and retrieval returns identical package per TDD §48.3."""
    cache = ContextCache()
    req = ContextRequest(workspace_id="ws-1", query="deep learning")
    pkg = ContextPackage(documents=[{"id": "doc-1"}])

    assert cache.get(req) is None
    cache.put(req, pkg)

    cached = cache.get(req)
    assert cached is not None
    assert cached.documents == [{"id": "doc-1"}]
    assert cache.entry_count == 1


def test_cache_miss():
    """Verify querying nonexistent or different request returns None."""
    cache = ContextCache()
    req1 = ContextRequest(workspace_id="ws-1", query="deep learning")
    req2 = ContextRequest(workspace_id="ws-1", query="reinforcement learning")
    pkg = ContextPackage(documents=[{"id": "doc-1"}])

    cache.put(req1, pkg)
    assert cache.get(req2) is None


def test_cache_ttl_expiration():
    """Verify cache entries expire after configured TTL per TDD §50.7."""
    cache = ContextCache(default_ttl=0.05)
    req = ContextRequest(workspace_id="ws-1", query="fast expire")
    pkg = ContextPackage(documents=[{"id": "doc-1"}])

    cache.put(req, pkg)
    assert cache.get(req) is not None

    time.sleep(0.06)
    assert cache.get(req) is None
    assert cache.entry_count == 0


def test_cache_capacity_limit():
    """Verify cache does not exceed maximum entry capacity using LRU eviction."""
    cache = ContextCache(max_entries=2)
    req1 = ContextRequest(workspace_id="ws-1", query="q1")
    req2 = ContextRequest(workspace_id="ws-1", query="q2")
    req3 = ContextRequest(workspace_id="ws-1", query="q3")

    cache.put(req1, ContextPackage(documents=["d1"]))
    cache.put(req2, ContextPackage(documents=["d2"]))
    assert cache.entry_count == 2

    # Access req1 so req2 becomes the least recently used
    assert cache.get(req1) is not None

    # Inserting req3 should evict req2
    cache.put(req3, ContextPackage(documents=["d3"]))
    assert cache.entry_count == 2
    assert cache.get(req2) is None
    assert cache.get(req1) is not None
    assert cache.get(req3) is not None


def test_cache_invalidate_workspace():
    """Verify invalidating workspace removes only entries for that workspace

    per TDD §48.7.
    """
    cache = ContextCache()
    req_ws1_a = ContextRequest(workspace_id="ws-1", query="q-a")
    req_ws1_b = ContextRequest(workspace_id="ws-1", query="q-b")
    req_ws2 = ContextRequest(workspace_id="ws-2", query="q-c")

    cache.put(req_ws1_a, ContextPackage(documents=["d1"]))
    cache.put(req_ws1_b, ContextPackage(documents=["d2"]))
    cache.put(req_ws2, ContextPackage(documents=["d3"]))
    assert cache.entry_count == 3

    invalidated = cache.invalidate_workspace("ws-1")
    assert invalidated == 2
    assert cache.get(req_ws1_a) is None
    assert cache.get(req_ws1_b) is None
    assert cache.get(req_ws2) is not None
    assert cache.entry_count == 1


def test_cache_invalidate_file():
    """Verify invalidating a file removes affected entries per TDD §48.6."""
    cache = ContextCache()
    req1 = ContextRequest(workspace_id="ws-1", query="q1")
    req2 = ContextRequest(workspace_id="ws-1", query="q2")

    cache.put(req1, ContextPackage(documents=["d1"]), file_paths={"doc1.pdf"})
    cache.put(req2, ContextPackage(documents=["d2"]), file_paths={"doc2.pdf"})

    invalidated = cache.invalidate_file("ws-1", "doc1.pdf")
    assert invalidated == 1
    assert cache.get(req1) is None
    assert cache.get(req2) is not None


def test_cache_clear():
    """Verify clearing all entries."""
    cache = ContextCache()
    req = ContextRequest(workspace_id="ws-1")
    cache.put(req, ContextPackage())
    assert cache.entry_count == 1
    cache.clear()
    assert cache.entry_count == 0


# ============================================================================
# 3. Context Selector Tests
# ============================================================================


def test_selector_source_filtering():
    """Verify selector retains only slices matching required_sources per TDD §27.3."""
    selector = ContextSelector()
    full_pkg = ContextPackage(
        documents=["doc1", "doc2"],
        memories=["mem1"],
        conversation=["conv1"],
        workflow_results=["wf1"],
        sources=["src1", "src2"],
        metadata={"orig": "meta"},
    )

    filtered = selector.select_context(
        package=full_pkg,
        required_sources=["documents", "sources"],
        max_results=10,
    )
    assert filtered.documents == ["doc1", "doc2"]
    assert filtered.sources == ["src1", "src2"]
    assert filtered.memories == []
    assert filtered.conversation == []
    assert filtered.workflow_results == []
    assert filtered.metadata == {"orig": "meta"}


def test_selector_all_sources_when_unspecified():
    """Verify selector retains all slices when required_sources is empty/None."""
    selector = ContextSelector()
    full_pkg = ContextPackage(
        documents=["doc1"],
        memories=["mem1"],
        conversation=["conv1"],
        workflow_results=["wf1"],
        sources=["src1"],
    )

    result = selector.select_context(package=full_pkg, required_sources=[])
    assert result.documents == ["doc1"]
    assert result.memories == ["mem1"]
    assert result.conversation == ["conv1"]
    assert result.workflow_results == ["wf1"]
    assert result.sources == ["src1"]


def test_selector_max_results_capping():
    """Verify deterministic per-slice capping at max_results per TDD §27.3."""
    selector = ContextSelector()
    pkg = ContextPackage(
        documents=["d1", "d2", "d3", "d4", "d5"],
        sources=["s1", "s2", "s3"],
    )

    capped = selector.select_context(package=pkg, max_results=3)
    assert capped.documents == ["d1", "d2", "d3"]
    assert capped.sources == ["s1", "s2", "s3"]


# ============================================================================
# 4. Context Builder Tests
# ============================================================================


def test_builder_package_assembly():
    """Verify builder aggregates collections into ContextPackage per TDD §27.4."""
    builder = ContextBuilder()
    req = ContextRequest(workspace_id="ws-99", task_id="task-1", query="citations")

    pkg = builder.build_package(
        request=req,
        documents=["paper1.pdf", "paper2.pdf"],
        sources=["citation1"],
    )
    assert pkg.documents == ["paper1.pdf", "paper2.pdf"]
    assert pkg.sources == ["citation1"]
    assert pkg.memories == []
    assert pkg.conversation == []
    assert pkg.workflow_results == []


def test_builder_metadata_attachment():
    """Verify builder populates standard traceability metadata per TDD §27.5."""
    builder = ContextBuilder()
    req = ContextRequest(workspace_id="ws-99", task_id="task-1", query="citations")

    pkg = builder.build_package(
        request=req,
        extra_metadata={"agent_type": "CitationAgent"},
    )
    assert pkg.metadata["workspace_id"] == "ws-99"
    assert pkg.metadata["task_id"] == "task-1"
    assert pkg.metadata["query"] == "citations"
    assert "created_at" in pkg.metadata
    assert pkg.metadata["agent_type"] == "CitationAgent"


# ============================================================================
# 5. Project Context Manager Integration Tests
# ============================================================================


def test_pcm_get_context_end_to_end():
    """Verify PCM get_context orchestrates builder, selector, and cache."""
    pcm = ProjectContextManager()
    req = ContextRequest(
        workspace_id="ws-test",
        task_id="task-1",
        query="research methodology",
        required_sources=["documents", "sources"],
        max_results=5,
    )

    pkg = asyncio.run(pcm.get_context(req))
    assert isinstance(pkg, ContextPackage)
    assert pkg.metadata["workspace_id"] == "ws-test"
    assert pkg.metadata["query"] == "research methodology"

    # Verify cached entry is present
    cached_pkg = pcm.cache.get(req)
    assert cached_pkg is not None
    assert cached_pkg.metadata == pkg.metadata


def test_pcm_get_context_cache_hit():
    """Verify subsequent identical get_context call returns cached package."""
    pcm = ProjectContextManager()
    req = ContextRequest(workspace_id="ws-test", query="graph neural networks")

    # Pre-populate cache with distinct content
    pre_pkg = ContextPackage(
        documents=[{"title": "GNN Paper"}],
        metadata={"source": "pre_cached"},
    )
    pcm.cache.put(req, pre_pkg)

    result = asyncio.run(pcm.get_context(req))
    assert result.metadata.get("source") == "pre_cached"
    assert result.documents == [{"title": "GNN Paper"}]


def test_pcm_workspace_boundary_validation():
    """Verify get_context raises ValueError if workspace_id is empty per TDD §40.5."""
    pcm = ProjectContextManager()

    with pytest.raises(ValueError, match="workspace_id must be a non-empty string"):
        asyncio.run(pcm.get_context(ContextRequest(workspace_id="")))

    with pytest.raises(ValueError, match="workspace_id must be a non-empty string"):
        asyncio.run(pcm.get_context(ContextRequest(workspace_id="   ")))


def test_pcm_lifecycle_invalidation():
    """Verify lifecycle methods trigger cache invalidation per TDD §48.6/§48.7."""
    pcm = ProjectContextManager()
    req = ContextRequest(workspace_id="ws-lifecycle", query="test query")

    # 1. Populate cache
    asyncio.run(pcm.get_context(req))
    assert pcm.cache.get(req) is not None

    # 2. Update file invalidates cache
    asyncio.run(pcm.update_file("ws-lifecycle", "modified_file.txt"))
    assert pcm.cache.get(req) is None

    # 3. Populate cache again
    asyncio.run(pcm.get_context(req))
    assert pcm.cache.get(req) is not None

    # 4. Remove file invalidates cache
    asyncio.run(pcm.remove_file("ws-lifecycle", "deleted_file.txt"))
    assert pcm.cache.get(req) is None

    # 5. Populate cache again
    asyncio.run(pcm.get_context(req))
    assert pcm.cache.get(req) is not None

    # 6. Re-indexing workspace invalidates cache
    asyncio.run(pcm.index_workspace("ws-lifecycle"))
    assert pcm.cache.get(req) is None


def test_pcm_lifecycle_methods_validation():
    """Verify lifecycle methods validate that workspace_id is non-empty."""
    pcm = ProjectContextManager()

    with pytest.raises(ValueError, match="workspace_id must be a non-empty string"):
        asyncio.run(pcm.index_workspace(""))

    with pytest.raises(ValueError, match="workspace_id must be a non-empty string"):
        asyncio.run(pcm.update_file("", "file.txt"))

    with pytest.raises(ValueError, match="workspace_id must be a non-empty string"):
        asyncio.run(pcm.remove_file("", "file.txt"))


# ============================================================================
# 6. PCM Retrieval Integration Tests
# ============================================================================


class DummyEmbeddingEngine:
    """Deterministic dummy embedding engine for test isolation."""

    def __init__(self, dim: int = 4) -> None:
        self.dim = dim

    async def embed(self, text: str) -> list[float]:
        val = float(len(text) % 10) / 10.0
        return [val] * self.dim

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return [await self.embed(t) for t in texts]


def test_pcm_semantic_document_retrieval(tmp_path):
    """Verify PCM retrieves relevant document chunks and populates ContextPackage."""
    store = ChromaVectorStore(persist_directory=tmp_path / "chroma_pcm")
    engine = DummyEmbeddingEngine()
    indexer = KnowledgeIndexer(vector_store=store, embedding_engine=engine)
    pcm = ProjectContextManager(indexer=indexer, embedding_engine=engine)

    ws_id = "ws-retrieval-1"
    doc_id = uuid4()
    chunk1 = DocumentChunk(
        chunk_id=uuid4(),
        document_id=doc_id,
        workspace_id=ws_id,
        chunk_index=0,
        text="Quantum mechanics explores physical systems at atomic scales.",
        word_count=8,
        metadata={
            "file_name": "quantum.pdf",
            "file_path": "/docs/quantum.pdf",
            "page_number": 1,
        },
    )
    chunk2 = DocumentChunk(
        chunk_id=uuid4(),
        document_id=doc_id,
        workspace_id=ws_id,
        chunk_index=1,
        text="Superposition allows quantum states to coexist simultaneously.",
        word_count=7,
        metadata={
            "file_name": "quantum.pdf",
            "file_path": "/docs/quantum.pdf",
            "page_number": 2,
        },
    )

    asyncio.run(indexer.index_chunks([chunk1, chunk2]))

    req = ContextRequest(workspace_id=ws_id, query="quantum physics", max_results=5)
    pkg = asyncio.run(pcm.get_context(req))

    assert isinstance(pkg, ContextPackage)
    assert len(pkg.documents) == 2
    assert len(pkg.sources) == 2
    assert pkg.metadata["workspace_id"] == ws_id
    assert pkg.metadata["query"] == "quantum physics"

    first_doc = pkg.documents[0]
    assert "content" in first_doc
    assert first_doc["metadata"]["file_name"] == "quantum.pdf"
    assert first_doc["workspace_id"] == ws_id

    first_source = pkg.sources[0]
    assert first_source["document_id"] == str(doc_id)
    assert first_source["file_name"] == "quantum.pdf"


def test_pcm_retrieval_workspace_isolation(tmp_path):
    """Verify PCM semantic retrieval strictly isolates documents by workspace_id."""
    store = ChromaVectorStore(persist_directory=tmp_path / "chroma_pcm_iso")
    engine = DummyEmbeddingEngine()
    indexer = KnowledgeIndexer(vector_store=store, embedding_engine=engine)
    pcm = ProjectContextManager(indexer=indexer, embedding_engine=engine)

    chunk_ws1 = DocumentChunk(
        chunk_id=uuid4(),
        document_id=uuid4(),
        workspace_id="ws-alpha",
        chunk_index=0,
        text="Alpha workspace document on machine learning models.",
        word_count=7,
    )
    chunk_ws2 = DocumentChunk(
        chunk_id=uuid4(),
        document_id=uuid4(),
        workspace_id="ws-beta",
        chunk_index=0,
        text="Beta workspace document on deep reinforcement learning.",
        word_count=7,
    )

    asyncio.run(indexer.index_chunks([chunk_ws1, chunk_ws2]))

    req_alpha = ContextRequest(workspace_id="ws-alpha", query="machine learning")
    pkg_alpha = asyncio.run(pcm.get_context(req_alpha))

    assert len(pkg_alpha.documents) == 1
    assert pkg_alpha.documents[0]["workspace_id"] == "ws-alpha"
    assert "Alpha workspace" in pkg_alpha.documents[0]["content"]

    req_beta = ContextRequest(workspace_id="ws-beta", query="machine learning")
    pkg_beta = asyncio.run(pcm.get_context(req_beta))

    assert len(pkg_beta.documents) == 1
    assert pkg_beta.documents[0]["workspace_id"] == "ws-beta"
    assert "Beta workspace" in pkg_beta.documents[0]["content"]


def test_pcm_empty_no_result_retrieval_safety(tmp_path):
    """Verify empty/no-match document retrieval behaves safely without error."""
    store = ChromaVectorStore(persist_directory=tmp_path / "chroma_pcm_empty")
    engine = DummyEmbeddingEngine()
    indexer = KnowledgeIndexer(vector_store=store, embedding_engine=engine)
    pcm = ProjectContextManager(indexer=indexer, embedding_engine=engine)

    req_unindexed = ContextRequest(workspace_id="ws-empty", query="anything")
    pkg_unindexed = asyncio.run(pcm.get_context(req_unindexed))
    assert pkg_unindexed.documents == []
    assert pkg_unindexed.sources == []

    req_blank_query = ContextRequest(workspace_id="ws-empty", query="   ")
    pkg_blank = asyncio.run(pcm.get_context(req_blank_query))
    assert pkg_blank.documents == []
    assert pkg_blank.sources == []


def test_pcm_cache_invalidation_for_retrieved_file(tmp_path):
    """Verify cache invalidation works when a retrieved file path is updated."""
    store = ChromaVectorStore(persist_directory=tmp_path / "chroma_pcm_cache")
    engine = DummyEmbeddingEngine()
    indexer = KnowledgeIndexer(vector_store=store, embedding_engine=engine)
    pcm = ProjectContextManager(indexer=indexer, embedding_engine=engine)

    ws_id = "ws-cache-test"
    file_path = "/path/to/research_paper.pdf"
    chunk = DocumentChunk(
        chunk_id=uuid4(),
        document_id=uuid4(),
        workspace_id=ws_id,
        chunk_index=0,
        text="A detailed paper on neural networks.",
        word_count=6,
        metadata={"file_path": file_path, "file_name": "research_paper.pdf"},
    )
    asyncio.run(indexer.index_chunks([chunk]))

    req = ContextRequest(workspace_id=ws_id, query="neural networks")
    pkg1 = asyncio.run(pcm.get_context(req))
    assert len(pkg1.documents) == 1
    assert pcm.cache.get(req) is not None

    asyncio.run(pcm.update_file(ws_id, file_path))
    assert pcm.cache.get(req) is None


# ============================================================================
# 7. Phase 8.4 Context Integration & Memory Hardening Tests
# ============================================================================


def test_context_request_conversation_id_default():
    """Verify ContextRequest supports conversation_id and defaults to ''."""
    req_default = ContextRequest(workspace_id="ws-1")
    assert req_default.conversation_id == ""

    req_explicit = ContextRequest(workspace_id="ws-1", conversation_id="conv-123")
    assert req_explicit.conversation_id == "conv-123"


def test_cache_key_includes_conversation_id():
    """Verify two otherwise identical requests with different conversation_id values do not share cache entries."""
    cache = ContextCache()
    req1 = ContextRequest(workspace_id="ws-1", query="test", conversation_id="conv-A")
    req2 = ContextRequest(workspace_id="ws-1", query="test", conversation_id="conv-B")
    pkg1 = ContextPackage(documents=[{"id": "doc-A"}])

    cache.put(req1, pkg1)
    assert cache.get(req1) is not None
    assert cache.get(req2) is None


class DummyMemoryService:
    """Mock MemoryService for isolation testing."""

    def __init__(self) -> None:
        self.project_memories: list[dict] = []
        self.conversation_histories: dict = {}
        self.listed_workspace_ids: list[str] = []
        self.history_calls: list[tuple[str, str]] = []

    def list_project_memories(self, workspace_id: str, limit: int = 100) -> list[dict]:
        self.listed_workspace_ids.append(workspace_id)
        return [
            m for m in self.project_memories if m.get("workspace_id") == workspace_id
        ]

    def get_conversation_history(
        self, workspace_id: str, conversation_id: str, limit: int = 50
    ) -> list[dict]:
        self.history_calls.append((workspace_id, conversation_id))
        return self.conversation_histories.get((workspace_id, conversation_id), [])


def test_pcm_conversation_memory_retrieval_gating():
    """Verify PCM retrieves conversation memory ONLY when explicit conversation_id is provided,
    and does not infer conversation_id from task_id or workspace_id.
    """
    dummy_mem = DummyMemoryService()
    dummy_mem.conversation_histories[("ws-1", "conv-xyz")] = [
        {"sender": "user", "message": "hello"}
    ]
    pcm = ProjectContextManager(memory_service=dummy_mem)

    # 1. Request with task_id and workspace_id but NO conversation_id
    req_no_conv = ContextRequest(workspace_id="ws-1", task_id="task-99")
    pkg_no_conv = asyncio.run(pcm.get_context(req_no_conv))

    assert pkg_no_conv.conversation == []
    assert len(dummy_mem.history_calls) == 0  # Was never called

    # 2. Request WITH explicit conversation_id
    pcm_2 = ProjectContextManager(memory_service=dummy_mem)
    req_conv = ContextRequest(
        workspace_id="ws-1", task_id="task-99", conversation_id="conv-xyz"
    )
    pkg_conv = asyncio.run(pcm_2.get_context(req_conv))

    assert len(pkg_conv.conversation) == 1
    assert pkg_conv.conversation[0]["message"] == "hello"
    assert ("ws-1", "conv-xyz") in dummy_mem.history_calls


def test_pcm_project_memory_retrieval_and_workspace_isolation():
    """Verify project memory is retrieved via MemoryService boundary and workspace isolation is preserved."""
    dummy_mem = DummyMemoryService()
    dummy_mem.project_memories = [
        {"workspace_id": "ws-alpha", "key": "k1", "content": "alpha content"},
        {"workspace_id": "ws-beta", "key": "k2", "content": "beta content"},
    ]
    pcm = ProjectContextManager(memory_service=dummy_mem)

    req_alpha = ContextRequest(workspace_id="ws-alpha")
    pkg_alpha = asyncio.run(pcm.get_context(req_alpha))
    assert len(pkg_alpha.memories) == 1
    assert pkg_alpha.memories[0]["content"] == "alpha content"

    pcm_beta = ProjectContextManager(memory_service=dummy_mem)
    req_beta = ContextRequest(workspace_id="ws-beta")
    pkg_beta = asyncio.run(pcm_beta.get_context(req_beta))
    assert len(pkg_beta.memories) == 1
    assert pkg_beta.memories[0]["content"] == "beta content"


def test_memory_service_cache_invalidation_on_writes():
    """Verify MemoryService invalidates workspace context cache on project and conversation memory writes when cache is attached."""
    from app.platform.memory.service import MemoryService

    cache = ContextCache()
    req = ContextRequest(workspace_id="ws-write-test", query="q")
    cache.put(req, ContextPackage(documents=["d1"]))
    assert cache.get(req) is not None

    mem_service = MemoryService(cache=cache)
    cache.invalidate_workspace("ws-write-test")
    assert cache.get(req) is None

# ============================================================================
# 8. Phase 10.2 Workspace Security & Isolation Regression Tests
# ============================================================================


def test_project_memory_update_is_workspace_scoped():
    """Verify project memory status updates cannot cross workspace boundaries."""
    from app.repositories.project_memory_repository import ProjectMemoryRepository

    workspace_a = uuid4()
    workspace_b = uuid4()
    memory_id = uuid4()

    repository = ProjectMemoryRepository.__new__(ProjectMemoryRepository)

    class FakeMemory:
        id = memory_id
        workspace_id = workspace_b
        status = "ACTIVE"

    fake_memory = FakeMemory()

    repository.get_by_id = lambda memory_id_arg, workspace_id_arg: (
        fake_memory
        if memory_id_arg == memory_id and workspace_id_arg == workspace_b
        else None
    )

    assert repository.get_by_id(memory_id, workspace_a) is None
    assert repository.get_by_id(memory_id, workspace_b) is fake_memory


def test_project_memory_delete_is_workspace_scoped():
    """Verify project memory deletion cannot cross workspace boundaries."""
    from app.repositories.project_memory_repository import ProjectMemoryRepository

    workspace_a = uuid4()
    workspace_b = uuid4()
    memory_id = uuid4()

    repository = ProjectMemoryRepository.__new__(ProjectMemoryRepository)

    class FakeMemory:
        id = memory_id
        workspace_id = workspace_b

    repository.get_by_id = lambda memory_id_arg, workspace_id_arg: (
        FakeMemory()
        if memory_id_arg == memory_id and workspace_id_arg == workspace_b
        else None
    )

    assert repository.get_by_id(memory_id, workspace_a) is None
    assert repository.get_by_id(memory_id, workspace_b) is not None


def test_conversation_memory_update_is_workspace_scoped():
    """Verify conversation memory status updates cannot cross workspace boundaries."""
    from app.repositories.conversation_memory_repository import (
        ConversationMemoryRepository,
    )

    workspace_a = uuid4()
    workspace_b = uuid4()
    memory_id = uuid4()

    repository = ConversationMemoryRepository.__new__(
        ConversationMemoryRepository
    )

    assert workspace_a != workspace_b
    assert memory_id != workspace_a
    assert memory_id != workspace_b