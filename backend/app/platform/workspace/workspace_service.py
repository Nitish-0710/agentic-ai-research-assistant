from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING
from uuid import UUID

from app.platform.workspace.domain import Workspace, WorkspaceStatus
from app.platform.workspace.file_access import ControlledFileAccess
from app.platform.workspace.manager import WorkspaceManager
from app.platform.workspace.validation import (
    WorkspaceNotFoundError,
    WorkspaceValidationError,
    validate_workspace_name,
    validate_workspace_root,
)
from app.schemas.workspace import WorkspaceCreate

if TYPE_CHECKING:
    from app.platform.context_manager.manager import ProjectContextManager
    from app.repositories.workspace_repository import WorkspaceRepository


class WorkspaceService:
    """Application and platform service for workspace lifecycle operations

    per TDD §14.4.
    """

    def __init__(
        self,
        repository: WorkspaceRepository,
        manager: WorkspaceManager | None = None,
        context_manager: ProjectContextManager | None = None,
    ) -> None:
        self.repository = repository
        self.manager = manager or WorkspaceManager()
        self.context_manager = context_manager

    def register_workspace(
        self,
        name: str,
        root_path: str,
        owner_id: UUID | None = None,
    ) -> Workspace:
        """Register a new research workspace.

        Validates name and accessible root directory. Enforces TDD §40.4:
        Duplicate workspace names are permitted only when they refer to
        different directories. Initial lifecycle status is INDEXING.
        """
        valid_name = validate_workspace_name(name)
        valid_path = validate_workspace_root(root_path)
        norm_valid_path = os.path.normcase(os.path.abspath(str(valid_path)))

        existing_workspaces = self.repository.list_all()
        for ws in existing_workspaces:
            if ws.name == valid_name:
                norm_ws_path = os.path.normcase(
                    os.path.abspath(str(Path(ws.root_path).resolve()))
                )
                if norm_ws_path == norm_valid_path:
                    raise WorkspaceValidationError(
                        f"Workspace with name '{valid_name}' already exists"
                        f" for directory '{valid_path}'"
                    )

        create_dto = WorkspaceCreate(
            name=valid_name,
            root_path=str(valid_path),
            owner_id=owner_id,
            status=WorkspaceStatus.INDEXING.value,
        )
        return self.repository.create(create_dto)

    def get_workspace(self, workspace_id: UUID) -> Workspace:
        """Retrieve workspace information by ID.

        Raises WorkspaceNotFoundError if not found.
        """
        workspace = self.repository.get_by_id(workspace_id)
        if workspace is None:
            raise WorkspaceNotFoundError(f"Workspace '{workspace_id}' not found")
        return workspace

    def list_workspaces(self, owner_id: UUID | None = None) -> list[Workspace]:
        """List workspaces, optionally filtered by owner ID."""
        if owner_id is not None:
            return self.repository.list_for_user(owner_id)
        return self.repository.list_all()

    def rename_workspace(self, workspace_id: UUID, new_name: str) -> Workspace:
        """Rename an existing workspace.

        Preserves root_path immutability per the authoritative architecture.
        """
        valid_name = validate_workspace_name(new_name)
        workspace = self.get_workspace(workspace_id)
        norm_ws_path = os.path.normcase(
            os.path.abspath(str(Path(workspace.root_path).resolve()))
        )

        existing_workspaces = self.repository.list_all()
        for other in existing_workspaces:
            if other.id != workspace_id and other.name == valid_name:
                norm_other_path = os.path.normcase(
                    os.path.abspath(str(Path(other.root_path).resolve()))
                )
                if norm_other_path == norm_ws_path:
                    raise WorkspaceValidationError(
                        f"Workspace with name '{valid_name}' already exists"
                        f" for directory '{workspace.root_path}'"
                    )

        updated = self.repository.update(workspace_id, name=valid_name)
        if updated is None:
            raise WorkspaceNotFoundError(f"Workspace '{workspace_id}' not found")

        if (
            self.manager.active_workspace is not None
            and self.manager.active_workspace.id == workspace_id
        ):
            self.manager.open_workspace(updated)

        return updated

    def update_status(self, workspace_id: UUID, status: str) -> Workspace:
        """Update workspace lifecycle status."""
        self.get_workspace(workspace_id)
        updated = self.repository.update(workspace_id, status=status)
        if updated is None:
            raise WorkspaceNotFoundError(f"Workspace '{workspace_id}' not found")

        if (
            self.manager.active_workspace is not None
            and self.manager.active_workspace.id == workspace_id
        ):
            self.manager.open_workspace(updated)

        return updated

    def delete_workspace(self, workspace_id: UUID) -> bool:
        """Delete workspace registration.

        Per TDD §57.4, this removes the application/database registration only
        and strictly does not delete the user's actual local project files.
        """
        self.get_workspace(workspace_id)

        if (
            self.manager.active_workspace is not None
            and self.manager.active_workspace.id == workspace_id
        ):
            self.manager.close_active_workspace()

        deleted = self.repository.delete(workspace_id)
        if deleted and self.context_manager is not None:
            ws_str = str(workspace_id)
            if self.context_manager.cache is not None:
                self.context_manager.cache.invalidate_workspace(ws_str)
            if self.context_manager.indexer is not None:
                self.context_manager.indexer.remove_workspace(ws_str)
        return deleted


    def open_workspace(
        self,
        workspace_id: UUID,
    ) -> tuple[Workspace, ControlledFileAccess]:
        """Open a workspace, making it the active workspace and returning its

        controlled filesystem access boundary.
        """
        workspace = self.get_workspace(workspace_id)
        file_access = self.manager.open_workspace(workspace)
        return workspace, file_access
