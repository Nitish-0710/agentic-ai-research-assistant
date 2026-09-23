import os
from pathlib import Path

from fastapi import status

from app.core.exceptions import AppError


class WorkspaceValidationError(AppError):
    """Raised when workspace attributes fail validation."""

    def __init__(self, message: str, details: object | None = None) -> None:
        super().__init__(
            code="WORKSPACE_VALIDATION_ERROR",
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            details=details,
        )


class PathTraversalError(AppError):
    """Raised when a path escapes the authorized workspace root."""

    def __init__(self, message: str, details: object | None = None) -> None:
        super().__init__(
            code="PATH_TRAVERSAL_DETECTED",
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            details=details,
        )


class WorkspaceNotFoundError(AppError):
    """Raised when a requested workspace does not exist."""

    def __init__(self, message: str, details: object | None = None) -> None:
        super().__init__(
            code="WORKSPACE_NOT_FOUND",
            message=message,
            status_code=status.HTTP_404_NOT_FOUND,
            details=details,
        )


def validate_workspace_name(name: str) -> str:
    """Validate workspace name per TDD §40.4.

    Rule: Workspace name cannot be empty.
    """
    if not isinstance(name, str):
        raise WorkspaceValidationError("Workspace name must be a string")

    cleaned = name.strip()
    if not cleaned:
        raise WorkspaceValidationError("Workspace name cannot be empty")

    if len(cleaned) > 255:
        raise WorkspaceValidationError("Workspace name cannot exceed 255 characters")

    return cleaned


def validate_workspace_root(root_path: str | Path) -> Path:
    """Validate workspace location per TDD §40.4.

    Rule: Workspace location must be accessible and must be an existing directory.
    """
    if not root_path:
        raise WorkspaceValidationError("Workspace root path cannot be empty")

    try:
        path = Path(root_path).resolve()
    except Exception as exc:
        raise WorkspaceValidationError(
            f"Invalid workspace path '{root_path}': {exc}"
        ) from exc

    if not path.exists():
        raise WorkspaceValidationError(f"Workspace location does not exist: '{path}'")

    if not path.is_dir():
        raise WorkspaceValidationError(
            f"Workspace location is not a directory: '{path}'"
        )

    if not os.access(path, os.R_OK):
        raise WorkspaceValidationError(
            f"Workspace location is not accessible for reading: '{path}'"
        )

    return path
