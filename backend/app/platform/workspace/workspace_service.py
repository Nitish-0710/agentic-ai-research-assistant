from __future__ import annotations

import asyncio
import concurrent.futures
import os
import threading
from pathlib import Path
from typing import TYPE_CHECKING, Any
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


_indexing_lock = threading.Lock()
_indexing_in_progress: set[str] = set()


def _run_async(coro: Any) -> Any:
    """Execute an async context-manager operation safely from sync service methods."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop is not None and loop.is_running():
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
            return executor.submit(asyncio.run, coro).result()
    return asyncio.run(coro)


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
            status=WorkspaceStatus.INDEXING.value,
        )
        workspace = self.repository.create(create_dto, owner_id=owner_id)
        if self.context_manager is not None:
            _run_async(
                self.context_manager.index_workspace(
                    str(workspace.id), root_path=workspace.root_path
                )
            )
            updated = self.repository.update(
                workspace.id, status=WorkspaceStatus.READY.value
            )
            if updated is not None:
                workspace = updated
        return workspace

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

    def get_file_access(self, workspace_id: UUID) -> ControlledFileAccess:
        """Get sandboxed ControlledFileAccess for an existing workspace."""
        workspace = self.get_workspace(workspace_id)
        return self.manager.create_file_access(workspace.root_path)

    def _trigger_background_indexing(self, workspace: Workspace) -> None:
        ws_key = str(workspace.id)
        with _indexing_lock:
            if ws_key in _indexing_in_progress:
                return
            _indexing_in_progress.add(ws_key)

        ctx_mgr = self.context_manager
        root_path = workspace.root_path
        ws_id = workspace.id

        def _worker() -> None:
            try:
                if ctx_mgr is not None:
                    _run_async(ctx_mgr.index_workspace(ws_key, root_path=root_path))
                from app.database.session import SessionLocal
                from app.repositories.workspace_repository import WorkspaceRepository

                db = SessionLocal()
                try:
                    WorkspaceRepository(db).update(
                        ws_id, status=WorkspaceStatus.READY.value
                    )
                finally:
                    db.close()
            finally:
                with _indexing_lock:
                    _indexing_in_progress.discard(ws_key)

        threading.Thread(target=_worker, daemon=True).start()

    def get_file_tree(
        self, workspace_id: UUID, subpath: str = "", recursive: bool = True
    ) -> list[dict[str, object]]:
        """Retrieve directory/file tree within the authorized workspace."""
        workspace = self.get_workspace(workspace_id)
        if (
            subpath == ""
            and self.context_manager is not None
            and workspace.status == WorkspaceStatus.INDEXING.value
        ):
            self._trigger_background_indexing(workspace)

        file_access = self.manager.create_file_access(workspace.root_path)
        return file_access.get_tree(path=subpath, recursive=recursive)

    def read_file(self, workspace_id: UUID, path: str) -> dict[str, object]:
        """Safely read text content and metadata of a file within the workspace."""
        file_access = self.get_file_access(workspace_id)
        content = file_access.read_text(path)
        info = file_access.get_file_info(path)
        return {
            "relative_path": info["relative_path"],
            "content": content,
            "size": info["size"],
            "modified_at": info["modified_at"],
        }

    def write_file(self, workspace_id: UUID, path: str, content: str) -> dict[str, object]:
        """Safely write text content to a file within the workspace."""
        file_access = self.get_file_access(workspace_id)
        info = file_access.write_text(path, content)
        if self.context_manager is not None:
            _run_async(
                self.context_manager.update_file(
                    str(workspace_id), path, root_path=file_access.root_path
                )
            )
        return {
            "relative_path": info["relative_path"],
            "content": content,
            "size": info["size"],
            "modified_at": info["modified_at"],
        }

    def create_file_or_dir(
        self, workspace_id: UUID, path: str, is_dir: bool = False, content: str = ""
    ) -> dict[str, object]:
        """Safely create a file or folder within the workspace."""
        file_access = self.get_file_access(workspace_id)
        if is_dir:
            return file_access.create_directory(path)
        created = file_access.create_file(path, content=content)
        if self.context_manager is not None:
            _run_async(
                self.context_manager.update_file(
                    str(workspace_id), path, root_path=file_access.root_path
                )
            )
        return created

    def rename_file_or_dir(
        self, workspace_id: UUID, old_path: str, new_path: str
    ) -> dict[str, object]:
        """Safely rename or move a file or folder within the workspace."""
        file_access = self.get_file_access(workspace_id)
        renamed = file_access.rename(old_path, new_path)
        if self.context_manager is not None:
            _run_async(self.context_manager.remove_file(str(workspace_id), old_path))
            _run_async(
                self.context_manager.update_file(
                    str(workspace_id), new_path, root_path=file_access.root_path
                )
            )
        return renamed

    def delete_file_or_dir(self, workspace_id: UUID, path: str) -> bool:
        """Safely delete a file or directory within the workspace."""
        file_access = self.get_file_access(workspace_id)
        deleted = file_access.delete(path)
        if deleted and self.context_manager is not None:
            _run_async(self.context_manager.remove_file(str(workspace_id), path))
        return deleted

    def get_file_metadata(self, workspace_id: UUID, path: str) -> dict[str, object]:
        """Retrieve metadata for a file or folder within the workspace."""
        file_access = self.get_file_access(workspace_id)
        return file_access.get_file_info(path)

