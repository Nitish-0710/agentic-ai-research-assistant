from __future__ import annotations

import json
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.conversation_memory import ConversationMemoryModel
from app.repositories.workflow_repository import to_uuid


class ConversationMemoryRepository:
    """Repository boundary for workspace conversation memory operations per TDD Phase 8.3."""

    def __init__(self, session: Session, auto_commit: bool = True) -> None:
        self.session = session
        self.auto_commit = auto_commit

    def add_message(
        self,
        workspace_id: str | UUID,
        conversation_id: str,
        sender: str,
        message: str,
        workflow_id: str | UUID | None = None,
        turn_index: int = 0,
        status: str = "ACTIVE",
        metadata: dict[str, Any] | None = None,
    ) -> ConversationMemoryModel:
        """Add a conversation message record scoped to a workspace and conversation ID."""
        ws_uuid = to_uuid(workspace_id)
        wf_uuid = to_uuid(workflow_id) if workflow_id else None
        meta_json = json.dumps(metadata) if metadata is not None else None

        model = ConversationMemoryModel(
            id=uuid4(),
            workspace_id=ws_uuid,
            workflow_id=wf_uuid,
            conversation_id=str(conversation_id),
            sender=str(sender),
            message=message,
            turn_index=turn_index,
            status=str(status),
            metadata_json=meta_json,
        )
        self.session.add(model)
        if self.auto_commit:
            self.session.commit()
            self.session.refresh(model)
        else:
            self.session.flush()

        return model

    def get_conversation_history(
        self,
        workspace_id: str | UUID,
        conversation_id: str,
        limit: int = 50,
        status: str | None = "ACTIVE",
    ) -> list[ConversationMemoryModel]:
        """Retrieve conversation history messages ordered chronologically."""
        ws_uuid = to_uuid(workspace_id)
        stmt = select(ConversationMemoryModel).where(
            ConversationMemoryModel.workspace_id == ws_uuid,
            ConversationMemoryModel.conversation_id == str(conversation_id),
        )
        if status:
            stmt = stmt.where(ConversationMemoryModel.status == str(status))

        stmt = stmt.order_by(
            ConversationMemoryModel.turn_index.asc(),
            ConversationMemoryModel.created_at.asc(),
        ).limit(limit)
        return list(self.session.execute(stmt).scalars().all())

    def get_workflow_conversation(
        self,
        workspace_id: str | UUID,
        workflow_id: str | UUID,
        limit: int = 50,
        status: str | None = "ACTIVE",
    ) -> list[ConversationMemoryModel]:
        """Retrieve conversation messages linked to a specific workflow execution."""
        ws_uuid = to_uuid(workspace_id)
        wf_uuid = to_uuid(workflow_id)
        stmt = select(ConversationMemoryModel).where(
            ConversationMemoryModel.workspace_id == ws_uuid,
            ConversationMemoryModel.workflow_id == wf_uuid,
        )
        if status:
            stmt = stmt.where(ConversationMemoryModel.status == str(status))

        stmt = stmt.order_by(ConversationMemoryModel.created_at.asc()).limit(limit)
        return list(self.session.execute(stmt).scalars().all())

    def list_by_workspace(
        self,
        workspace_id: str | UUID,
        limit: int = 100,
        status: str | None = "ACTIVE",
    ) -> list[ConversationMemoryModel]:
        """List all conversation memory records for a workspace."""
        ws_uuid = to_uuid(workspace_id)
        stmt = select(ConversationMemoryModel).where(
            ConversationMemoryModel.workspace_id == ws_uuid
        )
        if status:
            stmt = stmt.where(ConversationMemoryModel.status == str(status))

        stmt = stmt.order_by(ConversationMemoryModel.created_at.desc()).limit(limit)
        return list(self.session.execute(stmt).scalars().all())

    def update_status(
        self,
        memory_id: str | UUID,
        workspace_id: str | UUID,
        status: str,
    ) -> ConversationMemoryModel | None:
        """Update memory status only within the specified workspace."""
        mem_uuid = to_uuid(memory_id)
        ws_uuid = to_uuid(workspace_id)
        stmt = select(ConversationMemoryModel).where(
            ConversationMemoryModel.id == mem_uuid,
            ConversationMemoryModel.workspace_id == ws_uuid,
        )
        model = self.session.execute(stmt).scalar_one_or_none()
        if model is None:
            return None

        model.status = str(status)
        if self.auto_commit:
            self.session.commit()
            self.session.refresh(model)
        else:
            self.session.flush()

        return model

    def clear_conversation(
        self, workspace_id: str | UUID, conversation_id: str
    ) -> int:
        """Mark all messages in a conversation as ARCHIVED/deleted."""
        ws_uuid = to_uuid(workspace_id)
        stmt = select(ConversationMemoryModel).where(
            ConversationMemoryModel.workspace_id == ws_uuid,
            ConversationMemoryModel.conversation_id == str(conversation_id),
        )
        models = self.session.execute(stmt).scalars().all()
        count = 0
        for m in models:
            m.status = "ARCHIVED"
            count += 1

        if self.auto_commit:
            self.session.commit()
        else:
            self.session.flush()

        return count
