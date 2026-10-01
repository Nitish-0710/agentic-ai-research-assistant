from __future__ import annotations

import json
from typing import Any, Callable
from uuid import UUID

from sqlalchemy.orm import Session

from app.database.session import SessionLocal
from app.repositories.conversation_memory_repository import ConversationMemoryRepository
from app.repositories.project_memory_repository import ProjectMemoryRepository


class MemoryService:
    """High-level service boundary managing Project Memory and Conversation Memory

    lifecycle operations per TDD Phase 8.3 and Phase 8.4 cache integration.
    """

    def __init__(
        self,
        session_factory: Callable[[], Session] | None = None,
        session: Session | None = None,
        cache: Any | None = None,
    ) -> None:
        self.session_factory = session_factory
        self.session = session
        # Optional ContextCache reference.  When supplied, project/conversation
        # memory writes automatically invalidate the workspace context cache so
        # stale context is never served after a memory update.
        self._cache = cache

    def _get_session(self) -> Session:
        """Obtain a database session instance."""
        if self.session is not None:
            return self.session
        if self.session_factory is not None:
            return self.session_factory()
        return SessionLocal()

    def attach_cache(self, cache: Any) -> None:
        """Attach a ContextCache instance for automatic cache invalidation on memory writes."""
        self._cache = cache

    # ------------------------------------------------------------------ #
    # Project Memory Operations                                           #
    # ------------------------------------------------------------------ #
    def store_project_memory(
        self,
        workspace_id: str | UUID,
        key: str,
        content: str,
        category: str = "GENERAL",
        status: str = "ACTIVE",
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Store or update a workspace-scoped project memory entry."""
        db_session = self._get_session()
        should_close = self.session is None and self.session_factory is None
        try:
            repo = ProjectMemoryRepository(db_session)
            model = repo.create_or_update(
                workspace_id=workspace_id,
                key=key,
                content=content,
                category=category,
                status=status,
                metadata=metadata,
            )
            # Invalidate workspace context cache so the new memory is picked up
            if self._cache is not None:
                self._cache.invalidate_workspace(str(workspace_id))
            meta = json.loads(model.metadata_json) if model.metadata_json else {}
            return {
                "id": str(model.id),
                "workspace_id": str(model.workspace_id),
                "key": model.key,
                "content": model.content,
                "category": model.category,
                "status": model.status,
                "metadata": meta,
                "created_at": model.created_at.isoformat() if model.created_at else None,
                "updated_at": model.updated_at.isoformat() if model.updated_at else None,
            }
        finally:
            if should_close:
                db_session.close()

    def get_project_memory(
        self, workspace_id: str | UUID, key: str
    ) -> dict[str, Any] | None:
        """Retrieve a specific project memory entry by workspace_id and key."""
        db_session = self._get_session()
        should_close = self.session is None and self.session_factory is None
        try:
            repo = ProjectMemoryRepository(db_session)
            model = repo.get_by_key(workspace_id=workspace_id, key=key)
            if model is None:
                return None
            meta = json.loads(model.metadata_json) if model.metadata_json else {}
            return {
                "id": str(model.id),
                "workspace_id": str(model.workspace_id),
                "key": model.key,
                "content": model.content,
                "category": model.category,
                "status": model.status,
                "metadata": meta,
                "created_at": model.created_at.isoformat() if model.created_at else None,
                "updated_at": model.updated_at.isoformat() if model.updated_at else None,
            }
        finally:
            if should_close:
                db_session.close()

    def list_project_memories(
        self,
        workspace_id: str | UUID,
        category: str | None = None,
        status: str | None = "ACTIVE",
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """List active project memories for a given workspace."""
        db_session = self._get_session()
        should_close = self.session is None and self.session_factory is None
        try:
            repo = ProjectMemoryRepository(db_session)
            models = repo.list_by_workspace(
                workspace_id=workspace_id,
                category=category,
                status=status,
                limit=limit,
            )
            res: list[dict[str, Any]] = []
            for m in models:
                meta = json.loads(m.metadata_json) if m.metadata_json else {}
                res.append(
                    {
                        "id": str(m.id),
                        "workspace_id": str(m.workspace_id),
                        "key": m.key,
                        "content": m.content,
                        "category": m.category,
                        "status": m.status,
                        "metadata": meta,
                        "created_at": m.created_at.isoformat() if m.created_at else None,
                        "updated_at": m.updated_at.isoformat() if m.updated_at else None,
                    }
                )
            return res
        finally:
            if should_close:
                db_session.close()

    def search_project_memories(
        self,
        workspace_id: str | UUID,
        query: str | None = None,
        category: str | None = None,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """Search active project memories for a given workspace."""
        db_session = self._get_session()
        should_close = self.session is None and self.session_factory is None
        try:
            repo = ProjectMemoryRepository(db_session)
            models = repo.search(
                workspace_id=workspace_id,
                query_str=query,
                category=category,
                limit=limit,
            )
            res: list[dict[str, Any]] = []
            for m in models:
                meta = json.loads(m.metadata_json) if m.metadata_json else {}
                res.append(
                    {
                        "id": str(m.id),
                        "workspace_id": str(m.workspace_id),
                        "key": m.key,
                        "content": m.content,
                        "category": m.category,
                        "status": m.status,
                        "metadata": meta,
                    }
                )
            return res
        finally:
            if should_close:
                db_session.close()

    def archive_project_memory(
        self, workspace_id: str | UUID, key: str
    ) -> bool:
        """Mark a project memory entry as ARCHIVED."""
        db_session = self._get_session()
        should_close = self.session is None and self.session_factory is None
        try:
            repo = ProjectMemoryRepository(db_session)
            model = repo.get_by_key(workspace_id=workspace_id, key=key)
            if model is None:
                return False
            repo.update_status(
                model.id,
                workspace_id,
                "ARCHIVED",
            )
            return True
        finally:
            if should_close:
                db_session.close()

    # ------------------------------------------------------------------ #
    # Conversation Memory Operations                                     #
    # ------------------------------------------------------------------ #
    def store_conversation_message(
        self,
        workspace_id: str | UUID,
        conversation_id: str,
        sender: str,
        message: str,
        workflow_id: str | UUID | None = None,
        turn_index: int = 0,
        status: str = "ACTIVE",
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Record a conversation turn in workspace conversational memory."""
        db_session = self._get_session()
        should_close = self.session is None and self.session_factory is None
        try:
            repo = ConversationMemoryRepository(db_session)
            model = repo.add_message(
                workspace_id=workspace_id,
                conversation_id=conversation_id,
                sender=sender,
                message=message,
                workflow_id=workflow_id,
                turn_index=turn_index,
                status=status,
                metadata=metadata,
            )
            # Invalidate workspace context cache so the new conversation turn is picked up
            if self._cache is not None:
                self._cache.invalidate_workspace(str(workspace_id))
            meta = json.loads(model.metadata_json) if model.metadata_json else {}
            return {
                "id": str(model.id),
                "workspace_id": str(model.workspace_id),
                "workflow_id": str(model.workflow_id) if model.workflow_id else None,
                "conversation_id": model.conversation_id,
                "sender": model.sender,
                "message": model.message,
                "turn_index": model.turn_index,
                "status": model.status,
                "metadata": meta,
                "created_at": model.created_at.isoformat() if model.created_at else None,
            }
        finally:
            if should_close:
                db_session.close()

    def get_conversation_history(
        self,
        workspace_id: str | UUID,
        conversation_id: str,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Retrieve conversation history entries chronologically."""
        db_session = self._get_session()
        should_close = self.session is None and self.session_factory is None
        try:
            repo = ConversationMemoryRepository(db_session)
            models = repo.get_conversation_history(
                workspace_id=workspace_id,
                conversation_id=conversation_id,
                limit=limit,
            )
            res: list[dict[str, Any]] = []
            for m in models:
                meta = json.loads(m.metadata_json) if m.metadata_json else {}
                res.append(
                    {
                        "id": str(m.id),
                        "workspace_id": str(m.workspace_id),
                        "workflow_id": str(m.workflow_id) if m.workflow_id else None,
                        "conversation_id": m.conversation_id,
                        "sender": m.sender,
                        "message": m.message,
                        "turn_index": m.turn_index,
                        "metadata": meta,
                        "created_at": m.created_at.isoformat() if m.created_at else None,
                    }
                )
            return res
        finally:
            if should_close:
                db_session.close()

    def get_workflow_conversation(
        self,
        workspace_id: str | UUID,
        workflow_id: str | UUID,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Retrieve conversation messages linked to a specific workflow execution."""
        db_session = self._get_session()
        should_close = self.session is None and self.session_factory is None
        try:
            repo = ConversationMemoryRepository(db_session)
            models = repo.get_workflow_conversation(
                workspace_id=workspace_id,
                workflow_id=workflow_id,
                limit=limit,
            )
            res: list[dict[str, Any]] = []
            for m in models:
                meta = json.loads(m.metadata_json) if m.metadata_json else {}
                res.append(
                    {
                        "id": str(m.id),
                        "workspace_id": str(m.workspace_id),
                        "workflow_id": str(m.workflow_id) if m.workflow_id else None,
                        "conversation_id": m.conversation_id,
                        "sender": m.sender,
                        "message": m.message,
                        "turn_index": m.turn_index,
                        "metadata": meta,
                        "created_at": m.created_at.isoformat() if m.created_at else None,
                    }
                )
            return res
        finally:
            if should_close:
                db_session.close()

    def clear_conversation(
        self, workspace_id: str | UUID, conversation_id: str
    ) -> int:
        """Clear conversation history for a given conversation ID."""
        db_session = self._get_session()
        should_close = self.session is None and self.session_factory is None
        try:
            repo = ConversationMemoryRepository(db_session)
            return repo.clear_conversation(
                workspace_id=workspace_id,
                conversation_id=conversation_id,
            )
        finally:
            if should_close:
                db_session.close()
