from __future__ import annotations

import json
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.project_memory import ProjectMemoryModel
from app.repositories.workflow_repository import to_uuid


class ProjectMemoryRepository:
    """Repository boundary for workspace project-scoped persistent memory operations per TDD Phase 8.3."""

    def __init__(self, session: Session, auto_commit: bool = True) -> None:
        self.session = session
        self.auto_commit = auto_commit

    def create_or_update(
        self,
        workspace_id: str | UUID,
        key: str,
        content: str,
        category: str = "GENERAL",
        status: str = "ACTIVE",
        metadata: dict[str, Any] | None = None,
    ) -> ProjectMemoryModel:
        """Create or update a project memory entry for a given workspace and key."""
        ws_uuid = to_uuid(workspace_id)
        meta_json = json.dumps(metadata) if metadata is not None else None

        stmt = select(ProjectMemoryModel).where(
            ProjectMemoryModel.workspace_id == ws_uuid,
            ProjectMemoryModel.key == str(key),
        )
        model = self.session.execute(stmt).scalar_one_or_none()

        if model is None:
            model = ProjectMemoryModel(
                id=uuid4(),
                workspace_id=ws_uuid,
                key=str(key),
                content=content,
                category=str(category),
                status=str(status),
                metadata_json=meta_json,
            )
            self.session.add(model)
        else:
            model.content = content
            model.category = str(category)
            model.status = str(status)
            if meta_json is not None:
                model.metadata_json = meta_json

        if self.auto_commit:
            self.session.commit()
            self.session.refresh(model)
        else:
            self.session.flush()

        return model

    def get_by_id(
        self,
        memory_id: str | UUID,
        workspace_id: str | UUID,
    ) -> ProjectMemoryModel | None:
        """Retrieve a project memory only within the specified workspace."""
        mem_uuid = to_uuid(memory_id)
        ws_uuid = to_uuid(workspace_id)
        stmt = select(ProjectMemoryModel).where(
            ProjectMemoryModel.id == mem_uuid,
            ProjectMemoryModel.workspace_id == ws_uuid,
        )
        return self.session.execute(stmt).scalar_one_or_none()

    def get_by_key(
        self, workspace_id: str | UUID, key: str
    ) -> ProjectMemoryModel | None:
        """Retrieve a project memory entry by workspace_id and key."""
        ws_uuid = to_uuid(workspace_id)
        stmt = select(ProjectMemoryModel).where(
            ProjectMemoryModel.workspace_id == ws_uuid,
            ProjectMemoryModel.key == str(key),
        )
        return self.session.execute(stmt).scalar_one_or_none()

    def list_by_workspace(
        self,
        workspace_id: str | UUID,
        category: str | None = None,
        status: str | None = "ACTIVE",
        limit: int = 100,
    ) -> list[ProjectMemoryModel]:
        """List project memories for a given workspace."""
        ws_uuid = to_uuid(workspace_id)
        stmt = select(ProjectMemoryModel).where(
            ProjectMemoryModel.workspace_id == ws_uuid
        )
        if category:
            stmt = stmt.where(ProjectMemoryModel.category == str(category))
        if status:
            stmt = stmt.where(ProjectMemoryModel.status == str(status))

        stmt = stmt.order_by(ProjectMemoryModel.created_at.desc()).limit(limit)
        return list(self.session.execute(stmt).scalars().all())

    def search(
        self,
        workspace_id: str | UUID,
        query_str: str | None = None,
        category: str | None = None,
        limit: int = 20,
    ) -> list[ProjectMemoryModel]:
        """Search project memories by workspace, optional text query, and category."""
        ws_uuid = to_uuid(workspace_id)
        stmt = select(ProjectMemoryModel).where(
            ProjectMemoryModel.workspace_id == ws_uuid,
            ProjectMemoryModel.status == "ACTIVE",
        )
        if category:
            stmt = stmt.where(ProjectMemoryModel.category == str(category))
        if query_str and query_str.strip():
            pattern = f"%{query_str.strip()}%"
            stmt = stmt.where(
                (ProjectMemoryModel.key.ilike(pattern))
                | (ProjectMemoryModel.content.ilike(pattern))
            )

        stmt = stmt.order_by(ProjectMemoryModel.updated_at.desc()).limit(limit)
        return list(self.session.execute(stmt).scalars().all())

    def update_status(
        self,
        memory_id: str | UUID,
        workspace_id: str | UUID,
        status: str,
    ) -> ProjectMemoryModel | None:
        """Update memory status only within the specified workspace."""
        model = self.get_by_id(memory_id, workspace_id)
        if model is None:
            return None
        model.status = str(status)
        if self.auto_commit:
            self.session.commit()
            self.session.refresh(model)
        else:
            self.session.flush()
        return model

    def delete(
        self,
        memory_id: str | UUID,
        workspace_id: str | UUID,
    ) -> bool:
        """Delete a project memory entry only within the specified workspace."""
        model = self.get_by_id(memory_id, workspace_id)
        if model is None:
            return False
        self.session.delete(model)
        if self.auto_commit:
            self.session.commit()
        else:
            self.session.flush()
        return True
