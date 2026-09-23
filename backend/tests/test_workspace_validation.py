from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from app.platform.workspace.domain import Workspace, WorkspaceStatus
from app.platform.workspace.file_watcher import FileWatcherFoundation
from app.platform.workspace.manager import WorkspaceManager
from app.platform.workspace.validation import (
    WorkspaceValidationError,
    validate_workspace_name,
    validate_workspace_root,
)


def test_validate_workspace_name_success() -> None:
    assert validate_workspace_name("  My Research  ") == "My Research"
    assert validate_workspace_name("AI-Assistant") == "AI-Assistant"


def test_validate_workspace_name_failure() -> None:
    with pytest.raises(WorkspaceValidationError, match="cannot be empty"):
        validate_workspace_name("")

    with pytest.raises(WorkspaceValidationError, match="cannot be empty"):
        validate_workspace_name("   ")

    with pytest.raises(WorkspaceValidationError, match="must be a string"):
        validate_workspace_name(123)  # type: ignore

    with pytest.raises(WorkspaceValidationError, match="cannot exceed 255 characters"):
        validate_workspace_name("x" * 256)


def test_validate_workspace_root_success(tmp_path: Path) -> None:
    valid_dir = tmp_path / "valid_dir"
    valid_dir.mkdir()

    resolved = validate_workspace_root(valid_dir)
    assert resolved == valid_dir.resolve()
    assert resolved.is_dir()


def test_validate_workspace_root_failure(tmp_path: Path) -> None:
    with pytest.raises(WorkspaceValidationError, match="cannot be empty"):
        validate_workspace_root("")

    with pytest.raises(WorkspaceValidationError, match="does not exist"):
        validate_workspace_root(tmp_path / "missing_dir")

    regular_file = tmp_path / "some_file.txt"
    regular_file.write_text("hello", encoding="utf-8")

    with pytest.raises(WorkspaceValidationError, match="is not a directory"):
        validate_workspace_root(regular_file)


def test_file_watcher_foundation_minimal(tmp_path: Path) -> None:
    watcher = FileWatcherFoundation(tmp_path)

    assert watcher.root_path == tmp_path.resolve()
    assert watcher.is_running is False

    watcher.start()
    assert watcher.is_running is True

    watcher.stop()
    assert watcher.is_running is False


def test_workspace_manager_lifecycle(tmp_path: Path) -> None:
    manager = WorkspaceManager()
    assert manager.active_workspace is None
    assert manager.active_file_access is None

    ws_dir = tmp_path / "ws_dir"
    ws_dir.mkdir()
    ws = Workspace(
        id=uuid4(),
        name="Managed WS",
        root_path=str(ws_dir),
        status=WorkspaceStatus.INDEXING.value,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )

    file_access = manager.open_workspace(ws)
    assert manager.active_workspace == ws
    assert manager.active_file_access is file_access
    assert file_access.root_path == ws_dir.resolve()

    manager.close_active_workspace()
    assert manager.active_workspace is None
    assert manager.active_file_access is None
