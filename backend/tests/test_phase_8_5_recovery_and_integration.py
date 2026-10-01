from __future__ import annotations
from datetime import datetime
import asyncio
from uuid import uuid4

import pytest
from app.ai.agents.contracts import AgentResponse, AgentStatus
from app.ai.workflows.checkpoints import WorkflowCheckpoint, WorkflowCheckpointer
from app.ai.workflows.context_adapter import (
    transform_agent_responses_to_context_package,
    update_workflow_research_context,
)
from app.ai.workflows.execution import WorkflowExecutionEngine
from app.ai.workflows.state import WorkflowState, WorkflowStatus
from app.platform.context_manager import (
    ContextCache,
    ContextPackage,
    ContextRequest,
    ProjectContextManager,
)
from app.platform.knowledge.domain import DocumentChunk
from app.platform.knowledge.vector_store import (
    ChromaVectorStore,
    KnowledgeIndexer,
    VectorStoreError,
)
from app.platform.workspace.domain import Workspace, WorkspaceStatus
from app.platform.workspace.workspace_service import WorkspaceService
from app.repositories.workspace_repository import WorkspaceRepository

# def test_persistent_checkpoint_state_restoration_preserves_identity():
#     """Verify persisted workflow state can be restored through WorkflowPersistenceService."""
#     from app.ai.workflows.persistence import WorkflowPersistenceService

#     wf_id = str(uuid4())
#     ws_id = str(uuid4())

#     state = WorkflowState(
#         workflow_id=wf_id,
#         workspace_id=ws_id,
#         goal="Persistent checkpoint recovery test",
#         status=WorkflowStatus.RUNNING,
#         iteration=3,
#         current_plan={
#             "version": 1,
#             "objective": "Recover persisted state",
#             "status": "ACTIVE",
#         },
#         pending_tasks=[
#             {"id": "task-2", "objective": "Continue workflow", "status": "PENDING"}
#         ],
#         completed_tasks=[
#             {"id": "task-1", "objective": "Initial task", "status": "COMPLETED"}
#         ],
#         agent_results=[
#             {
#                 "agent_id": "research_agent",
#                 "execution_id": "exec-persisted-1",
#                 "status": "COMPLETED",
#                 "result": {"summary": "Persisted research result"},
#             }
#         ],
#     )

#     persistence = WorkflowPersistenceService()

#     persistence.persist_workflow_state(state)
#     persistence.persist_checkpoint(state)

#     restored = persistence.restore_workflow_state(workflow_id=wf_id, iteration=3)

#     assert restored["workflow_id"] == wf_id
#     assert restored["workspace_id"] == ws_id
#     assert restored["goal"] == "Persistent checkpoint recovery test"
#     assert restored["iteration"] == 3
#     assert restored["current_plan"]["objective"] == "Recover persisted state"
#     assert restored["completed_tasks"][0]["id"] == "task-1"
#     assert restored["pending_tasks"][0]["id"] == "task-2"
#     assert restored["agent_results"][0]["execution_id"] == "exec-persisted-1"


def test_workspace_deletion_cleans_cache_and_vector_store(tmp_path):
    """Verify WorkspaceService deletion triggers cache invalidation and vector store collection cleanup."""
    ws_id = uuid4()
    ws_str = str(ws_id)

    # Setup vector store & indexer
    store = ChromaVectorStore(persist_directory=tmp_path / "chroma_ws_del")
    engine_dummy = DummyEmbeddingEngine()
    indexer = KnowledgeIndexer(vector_store=store, embedding_engine=engine_dummy)

    chunk = DocumentChunk(
        chunk_id=uuid4(),
        document_id=uuid4(),
        workspace_id=ws_str,
        chunk_index=0,
        text="Sample workspace chunk",
        word_count=3,
    )
    asyncio.run(indexer.index_chunks([chunk]))
    assert store.count(ws_str) == 1

    # Setup ContextCache & ProjectContextManager
    cache = ContextCache()
    req = ContextRequest(workspace_id=ws_str, query="sample")
    cache.put(req, ContextPackage(documents=["d1"]))
    assert cache.get(req) is not None

    pcm = ProjectContextManager(cache=cache, indexer=indexer)

    # Setup Mock WorkspaceRepository
    class DummyWorkspaceRepo:
        def __init__(self):
            self.deleted_id = None

        def get_by_id(self, w_id):
            return Workspace(
                id=w_id,
                name="Test WS",
                root_path=str(tmp_path),
                status=WorkspaceStatus.READY.value,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )

        def delete(self, w_id):
            self.deleted_id = w_id
            return True

    repo = DummyWorkspaceRepo()
    ws_service = WorkspaceService(repository=repo, context_manager=pcm)

    # Delete workspace
    result = ws_service.delete_workspace(ws_id)
    assert result is True
    assert repo.deleted_id == ws_id

    # Verify context cache was invalidated
    assert cache.get(req) is None

    # Verify vector store collection was deleted
    assert store.count(ws_str) == 0


def test_workspace_deletion_propagates_vector_store_failure(tmp_path):
    """Verify genuine vector-store deletion failures are not silently swallowed."""
    ws_id = uuid4()

    class DummyWorkspaceRepo:
        def get_by_id(self, w_id):
            return Workspace(
                id=w_id,
                name="Test WS",
                root_path=str(tmp_path),
                status=WorkspaceStatus.READY.value,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )

        def delete(self, w_id):
            return True

    class FailingIndexer:
        def remove_workspace(self, workspace_id):
            raise VectorStoreError("vector store unavailable")

    cache = ContextCache()
    pcm = ProjectContextManager(cache=cache, indexer=FailingIndexer())
    ws_service = WorkspaceService(
        repository=DummyWorkspaceRepo(),
        context_manager=pcm,
    )

    with pytest.raises(VectorStoreError, match="vector store unavailable"):
        ws_service.delete_workspace(ws_id)


def test_context_adapter_restored_dict_agent_responses():
    """Verify context_adapter handles both AgentResponse objects and deserialized dict responses from restored checkpoints."""
    req = ContextRequest(workspace_id="ws-adapter-test", query="testing")

    # 1. Direct AgentResponse object
    agent_resp = AgentResponse(
        agent_id="writing_agent",
        execution_id="exec-101",
        status=AgentStatus.AVAILABLE,
        result="Draft section 1 complete.",
        evidence=[{"content": "Evidence item A"}],
        sources=[{"paper_id": "p1", "title": "Paper 1"}],
    )

    # 2. Deserialized dict from restored JSON checkpoint
    dict_resp = {
        "agent_id": "reviewer_agent",
        "execution_id": "exec-102",
        "status": "COMPLETED",
        "result": {"score": 8.5, "feedback": "Good clarity"},
        "evidence": [{"content": "Review note B"}],
        "sources": [{"paper_id": "p2", "title": "Paper 2"}],
    }

    pkg = transform_agent_responses_to_context_package(
        request=req,
        agent_responses=[agent_resp, dict_resp],
    )

    assert isinstance(pkg, ContextPackage)
    assert len(pkg.workflow_results) == 2
    assert pkg.workflow_results[0]["agent_id"] == "writing_agent"
    assert pkg.workflow_results[1]["agent_id"] == "reviewer_agent"
    assert len(pkg.sources) == 2
    assert len(pkg.documents) == 2


def test_update_workflow_research_context_workspace_scoping():
    """Verify update_workflow_research_context correctly uses workspace_id from state for ContextRequest."""
    ws_id = "ws-scoping-123"
    wf_id = "wf-456"

    state = WorkflowState(
        workflow_id=wf_id,
        workspace_id=ws_id,
        goal="Investigate LLM hallucination benchmarks",
        status=WorkflowStatus.RUNNING,
        agent_results=[
            {
                "agent_id": "search_agent",
                "execution_id": "exec-99",
                "status": "COMPLETED",
                "result": "Found 5 benchmark datasets",
            }
        ],
    )

    updated_state = update_workflow_research_context(state)
    assert "context" in updated_state
    pkg = updated_state["context"]
    assert isinstance(pkg, ContextPackage)
    assert pkg.metadata["workspace_id"] == ws_id


class DummyEmbeddingEngine:
    """Deterministic dummy embedding engine for test isolation."""

    def __init__(self, dim: int = 4) -> None:
        self.dim = dim

    async def embed(self, text: str) -> list[float]:
        val = float(len(text) % 10) / 10.0
        return [val] * self.dim

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return [await self.embed(t) for t in texts]
