from __future__ import annotations

from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from app.ai.orchestrator.dispatch import AgentDispatcher
from app.ai.orchestrator.registry import get_default_agent_registry
from app.ai.workflows.state import WorkflowStatus, create_initial_workflow_state
from app.database.base import Base
from app.platform.context_manager.manager import ProjectContextManager
from app.platform.knowledge.vector_store import ChromaVectorStore, KnowledgeIndexer
from app.platform.memory.service import MemoryService
from app.platform.workspace.workspace_service import WorkspaceService
from app.repositories.user_repository import UserRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.services.workflow_service import WorkflowService
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool


class FakeEmbeddingEngine:
    """Deterministic lightweight embedding engine for offline RAG tests."""

    async def embed(self, text: str) -> list[float]:
        val = float((sum(ord(c) for c in text) % 100) + 1) / 100.0
        return [val, 1.0 - val, 0.5, 0.25]

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return [await self.embed(t) for t in texts]


@pytest.fixture
def sqlite_session() -> Session:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def test_workspace_indexing_and_rag_context_retrieval(
    sqlite_session: Session, tmp_path: Path
) -> None:
    ws_dir = tmp_path / "ws"
    ws_dir.mkdir()
    (ws_dir / "notes.md").write_text(
        "# Federated Learning\n\nDifferential privacy preserves patient data.",
        encoding="utf-8",
    )
    (ws_dir / "summary.txt").write_text(
        "Cross-silo federated learning in hospitals improves generalization.",
        encoding="utf-8",
    )

    chroma_dir = tmp_path / "chroma"
    vector_store = ChromaVectorStore(persist_directory=chroma_dir)
    embedding_engine = FakeEmbeddingEngine()
    indexer = KnowledgeIndexer(
        vector_store=vector_store,
        embedding_engine=embedding_engine,
    )
    memory_service = MemoryService(session=sqlite_session)
    context_manager = ProjectContextManager(
        indexer=indexer,
        embedding_engine=embedding_engine,
        memory_service=memory_service,
    )

    user = UserRepository(sqlite_session).create("rag@example.com", "hashed")
    ws_repo = WorkspaceRepository(sqlite_session)
    ws_service = WorkspaceService(
        repository=ws_repo,
        context_manager=context_manager,
    )

    # 1. Registering workspace triggers indexing of .md and .txt files and sets READY
    workspace = ws_service.register_workspace(
        name="RAG Workspace",
        root_path=str(ws_dir),
        owner_id=user.id,
    )
    assert workspace.status == "READY"
    assert vector_store.count(workspace.id) >= 2

    # 2. Writing a new .txt file triggers incremental indexing
    ws_service.write_file(
        workspace.id,
        "findings.txt",
        "Secure aggregation reduces communication overhead in healthcare FL.",
    )
    assert vector_store.count(workspace.id) >= 3

    # 3. WorkflowService executes with context_manager and stores ProjectMemory
    wf_service = WorkflowService(session=sqlite_session, workspace_service=ws_service)
    created_state = wf_service.create_workflow(
        current_user=user,
        workspace_id=workspace.id,
        goal="Conduct literature review on federated learning",
    )
    final_state = wf_service.execute_workflow(
        current_user=user,
        workflow_id=created_state["workflow_id"],
    )
    assert final_state["status"] == WorkflowStatus.COMPLETED.value

    memories = memory_service.list_project_memories(workspace.id)
    assert len(memories) >= 1
    assert "Conduct literature review on federated learning" in memories[0]["content"]


def test_agent_dispatcher_injects_rag_context(
    sqlite_session: Session, tmp_path: Path
) -> None:
    ws_dir = tmp_path / "ws2"
    ws_dir.mkdir()
    (ws_dir / "paper_notes.md").write_text(
        "Transformer attention mechanisms in biomedical NLP.",
        encoding="utf-8",
    )

    chroma_dir = tmp_path / "chroma2"
    vector_store = ChromaVectorStore(persist_directory=chroma_dir)
    embedding_engine = FakeEmbeddingEngine()
    indexer = KnowledgeIndexer(
        vector_store=vector_store,
        embedding_engine=embedding_engine,
    )
    memory_service = MemoryService(session=sqlite_session)
    context_manager = ProjectContextManager(
        indexer=indexer,
        embedding_engine=embedding_engine,
        memory_service=memory_service,
    )

    ws_id = str(uuid4())
    memory_service.store_project_memory(
        workspace_id=ws_id,
        key="pref_style",
        content="Prefer IEEE citation style",
        category="PREFERENCE",
    )

    import asyncio

    asyncio.run(context_manager.index_workspace(ws_id, root_path=ws_dir))

    registry = get_default_agent_registry()
    dispatcher = AgentDispatcher(registry=registry, context_manager=context_manager)

    state = create_initial_workflow_state(
        workflow_id=str(uuid4()),
        goal="Analyze transformer attention papers",
        workspace_id=ws_id,
    )
    state["current_task"] = {
        "task_id": "task_1",
        "objective": "Analyze biomedical NLP attention mechanisms",
        "assigned_agent_id": "paper_analysis_agent",
        "input": {},
    }

    update: dict[str, Any] = dispatcher.dispatch_task(state)
    assert len(update["agent_results"]) == 1
    assert len(update["agent_results"][0].evidence) >= 1
