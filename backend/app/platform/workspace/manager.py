from pathlib import Path

from app.platform.workspace.domain import Workspace
from app.platform.workspace.file_access import ControlledFileAccess


class WorkspaceManager:
    """Workspace manager coordinating active workspace state and filesystem access

    per TDD §40.2.
    """

    def __init__(self) -> None:
        self._active_workspace: Workspace | None = None
        self._active_file_access: ControlledFileAccess | None = None

    @property
    def active_workspace(self) -> Workspace | None:
        """Return the current active workspace, if one is open."""
        return self._active_workspace

    @property
    def active_file_access(self) -> ControlledFileAccess | None:
        """Return the controlled file access for the active workspace."""
        return self._active_file_access

    def open_workspace(self, workspace: Workspace) -> ControlledFileAccess:
        """Open a workspace, making it active and establishing

        controlled filesystem access.
        """
        file_access = ControlledFileAccess(workspace.root_path)
        self._active_workspace = workspace
        self._active_file_access = file_access
        return file_access

    def close_active_workspace(self) -> None:
        """Close the currently active workspace."""
        self._active_workspace = None
        self._active_file_access = None

    def create_file_access(self, root_path: str | Path) -> ControlledFileAccess:
        """Create controlled file access for an authorized workspace path.

        Validates that root_path is an existing, accessible directory using the
        same authorization boundary applied during workspace registration.
        Raises WorkspaceValidationError if the path is not authorized.
        """
        from app.platform.workspace.validation import validate_workspace_root

        validate_workspace_root(root_path)
        return ControlledFileAccess(root_path)
