"""Workspace platform package."""

from app.platform.workspace.domain import Workspace, WorkspaceStatus
from app.platform.workspace.file_access import ControlledFileAccess
from app.platform.workspace.file_watcher import FileWatcherFoundation
from app.platform.workspace.manager import WorkspaceManager
from app.platform.workspace.validation import (
    PathTraversalError,
    WorkspaceNotFoundError,
    WorkspaceValidationError,
    validate_workspace_name,
    validate_workspace_root,
)
from app.platform.workspace.workspace_service import WorkspaceService
from app.repositories.workspace_repository import WorkspaceRepository

__all__ = [
    "ControlledFileAccess",
    "FileWatcherFoundation",
    "PathTraversalError",
    "Workspace",
    "WorkspaceManager",
    "WorkspaceNotFoundError",
    "WorkspaceRepository",
    "WorkspaceService",
    "WorkspaceStatus",
    "WorkspaceValidationError",
    "validate_workspace_name",
    "validate_workspace_root",
]
