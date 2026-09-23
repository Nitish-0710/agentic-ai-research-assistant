from __future__ import annotations

import asyncio
import time

import pytest
from app.platform.context_manager import (
    ContextBuilder,
    ContextCache,
    ContextPackage,
    ContextRequest,
    ContextSelector,
    ProjectContextManager,
)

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
