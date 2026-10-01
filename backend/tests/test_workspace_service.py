from collections.abc import Generator
from pathlib import Path

import pytest
from app.database.session import engine
from app.models.user import UserModel
from app.platform.workspace.domain import WorkspaceStatus
from app.platform.workspace.file_access import ControlledFileAccess
from app.platform.workspace.manager import WorkspaceManager
from app.platform.workspace.validation import (
    WorkspaceNotFoundError,
    WorkspaceValidationError,
)
from app.platform.workspace.workspace_service import WorkspaceService
from app.repositories.workspace_repository import WorkspaceRepository
from sqlalchemy.orm import Session


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    """Real PostgreSQL session with transactional rollback."""
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def workspace_service(db_session: Session) -> WorkspaceService:
    repo = WorkspaceRepository(db_session)
    manager = WorkspaceManager()
    return WorkspaceService(repository=repo, manager=manager)


# ── Registration ──────────────────────────────────────────────────────────────


def test_register_workspace_success(
    workspace_service: WorkspaceService, tmp_path: Path
) -> None:
    ws_dir = tmp_path / "research"
    ws_dir.mkdir()

    ws = workspace_service.register_workspace(
        name="Federated Learning",
        root_path=str(ws_dir),
    )

    assert ws.id is not None
    assert ws.name == "Federated Learning"
    assert ws.root_path == str(ws_dir.resolve())
    assert ws.status == WorkspaceStatus.INDEXING.value
    assert ws.owner_id is None


def test_register_workspace_strips_name(
    workspace_service: WorkspaceService, tmp_path: Path
) -> None:
    ws_dir = tmp_path / "proj"
    ws_dir.mkdir()

    ws = workspace_service.register_workspace(
        name="  Graph NN  ", root_path=str(ws_dir)
    )
    assert ws.name == "Graph NN"


def test_register_workspace_invalid_name(
    workspace_service: WorkspaceService, tmp_path: Path
) -> None:
    ws_dir = tmp_path / "proj"
    ws_dir.mkdir()

    with pytest.raises(WorkspaceValidationError, match="cannot be empty"):
        workspace_service.register_workspace(name="", root_path=str(ws_dir))

    with pytest.raises(WorkspaceValidationError, match="cannot be empty"):
        workspace_service.register_workspace(name="   ", root_path=str(ws_dir))


def test_register_workspace_invalid_root(workspace_service: WorkspaceService) -> None:
    with pytest.raises(WorkspaceValidationError, match="does not exist"):
        workspace_service.register_workspace(
            name="Ghost WS", root_path="C:\\non_existent_path_xyz\\abc"
        )


def test_register_workspace_duplicate_name_same_dir_rejected(
    workspace_service: WorkspaceService, tmp_path: Path
) -> None:
    """TDD §40.4: Duplicate names permitted only for different directories."""
    ws_dir = tmp_path / "shared_dir"
    ws_dir.mkdir()

    workspace_service.register_workspace(name="NLP Research", root_path=str(ws_dir))

    with pytest.raises(WorkspaceValidationError, match="already exists"):
        workspace_service.register_workspace(name="NLP Research", root_path=str(ws_dir))


def test_register_workspace_duplicate_name_different_dir_allowed(
    workspace_service: WorkspaceService, tmp_path: Path
) -> None:
    """TDD §40.4: same name is allowed for different directories."""
    dir_a = tmp_path / "dir_a"
    dir_b = tmp_path / "dir_b"
    dir_a.mkdir()
    dir_b.mkdir()

    ws1 = workspace_service.register_workspace(
        name="NLP Research", root_path=str(dir_a)
    )
    ws2 = workspace_service.register_workspace(
        name="NLP Research", root_path=str(dir_b)
    )

    assert ws1.id != ws2.id
    assert ws1.name == ws2.name


def test_register_workspace_with_owner(
    workspace_service: WorkspaceService, tmp_path: Path
) -> None:
    from uuid import uuid4

    ws_dir = tmp_path / "owned"
    ws_dir.mkdir()
    owner_id = uuid4()
    workspace_service.repository.session.add(
        UserModel(
            id=owner_id,
            email=f"owner-{owner_id}@test.local",
            password_hash="test-password-hash",
        )
    )
    workspace_service.repository.session.flush()

    ws = workspace_service.register_workspace(
        name="Owned WS", root_path=str(ws_dir), owner_id=owner_id
    )
    assert ws.owner_id == owner_id


# ── Retrieval ─────────────────────────────────────────────────────────────────


def test_get_workspace_found(
    workspace_service: WorkspaceService, tmp_path: Path
) -> None:
    ws_dir = tmp_path / "ws"
    ws_dir.mkdir()
    created = workspace_service.register_workspace("Retrieval WS", str(ws_dir))

    fetched = workspace_service.get_workspace(created.id)
    assert fetched.id == created.id
    assert fetched.name == "Retrieval WS"


def test_get_workspace_not_found(workspace_service: WorkspaceService) -> None:
    from uuid import uuid4

    with pytest.raises(WorkspaceNotFoundError):
        workspace_service.get_workspace(uuid4())


# ── Listing ───────────────────────────────────────────────────────────────────


def test_list_workspaces_all(
    workspace_service: WorkspaceService, tmp_path: Path
) -> None:
    d1, d2 = tmp_path / "d1", tmp_path / "d2"
    d1.mkdir()
    d2.mkdir()

    ws1 = workspace_service.register_workspace("WS-1", str(d1))
    ws2 = workspace_service.register_workspace("WS-2", str(d2))

    all_ws = workspace_service.list_workspaces()
    all_ids = {w.id for w in all_ws}
    assert ws1.id in all_ids
    assert ws2.id in all_ids


def test_list_workspaces_by_owner(
    workspace_service: WorkspaceService, tmp_path: Path
) -> None:
    from uuid import uuid4

    owner = uuid4()
    workspace_service.repository.session.add(
        UserModel(
            id=owner,
            email=f"owner-{owner}@test.local",
            password_hash="test-password-hash",
        )
    )
    workspace_service.repository.session.flush()

    d1, d2, d3 = tmp_path / "d1", tmp_path / "d2", tmp_path / "d3"
    for d in (d1, d2, d3):
        d.mkdir()

    ws1 = workspace_service.register_workspace("A", str(d1), owner_id=owner)
    ws2 = workspace_service.register_workspace("B", str(d2), owner_id=owner)
    workspace_service.register_workspace("C", str(d3))  # no owner

    owner_list = workspace_service.list_workspaces(owner_id=owner)
    owner_ids = {w.id for w in owner_list}
    assert ws1.id in owner_ids
    assert ws2.id in owner_ids
    assert len(owner_list) == 2


# ── Rename ────────────────────────────────────────────────────────────────────


def test_rename_workspace(workspace_service: WorkspaceService, tmp_path: Path) -> None:
    ws_dir = tmp_path / "ws"
    ws_dir.mkdir()
    ws = workspace_service.register_workspace("Old Name", str(ws_dir))

    renamed = workspace_service.rename_workspace(ws.id, "New Name")
    assert renamed.id == ws.id
    assert renamed.name == "New Name"
    assert renamed.root_path == ws.root_path  # root_path must be immutable


def test_rename_preserves_root_path(
    workspace_service: WorkspaceService, tmp_path: Path
) -> None:
    ws_dir = tmp_path / "immutable_dir"
    ws_dir.mkdir()
    ws = workspace_service.register_workspace("Before Rename", str(ws_dir))
    original_root = ws.root_path

    renamed = workspace_service.rename_workspace(ws.id, "After Rename")
    assert renamed.root_path == original_root


def test_rename_duplicate_same_dir_rejected(
    workspace_service: WorkspaceService, tmp_path: Path
) -> None:
    d1 = tmp_path / "d1"
    d1.mkdir()

    ws_a = workspace_service.register_workspace("Alpha", str(d1))
    ws_b = workspace_service.register_workspace("Beta", str(d1))  # same dir, diff name

    # Renaming ws_b to "Alpha" in the same dir should be rejected
    with pytest.raises(WorkspaceValidationError, match="already exists"):
        workspace_service.rename_workspace(ws_b.id, ws_a.name)


# ── Status Update ─────────────────────────────────────────────────────────────


def test_update_status(workspace_service: WorkspaceService, tmp_path: Path) -> None:
    ws_dir = tmp_path / "ws"
    ws_dir.mkdir()
    ws = workspace_service.register_workspace("Status WS", str(ws_dir))
    assert ws.status == WorkspaceStatus.INDEXING.value

    updated = workspace_service.update_status(ws.id, WorkspaceStatus.READY.value)
    assert updated.status == WorkspaceStatus.READY.value


def test_update_status_not_found(workspace_service: WorkspaceService) -> None:
    from uuid import uuid4

    with pytest.raises(WorkspaceNotFoundError):
        workspace_service.update_status(uuid4(), WorkspaceStatus.READY.value)


# ── Deletion ──────────────────────────────────────────────────────────────────


def test_delete_workspace_removes_registration(
    workspace_service: WorkspaceService, tmp_path: Path
) -> None:
    ws_dir = tmp_path / "ws"
    ws_dir.mkdir()
    ws = workspace_service.register_workspace("Delete Me", str(ws_dir))

    result = workspace_service.delete_workspace(ws.id)
    assert result is True

    with pytest.raises(WorkspaceNotFoundError):
        workspace_service.get_workspace(ws.id)


def test_delete_workspace_does_not_remove_files(
    workspace_service: WorkspaceService, tmp_path: Path
) -> None:
    """Per TDD §57.4: deletion must not touch the user's actual files."""
    ws_dir = tmp_path / "project_data"
    ws_dir.mkdir()
    important_file = ws_dir / "research_notes.txt"
    important_file.write_text("Do not delete me!", encoding="utf-8")

    ws = workspace_service.register_workspace("File Safety WS", str(ws_dir))
    workspace_service.delete_workspace(ws.id)

    assert ws_dir.exists()
    assert important_file.exists()
    assert important_file.read_text(encoding="utf-8") == "Do not delete me!"


def test_delete_active_workspace_clears_manager(
    workspace_service: WorkspaceService, tmp_path: Path
) -> None:
    ws_dir = tmp_path / "ws"
    ws_dir.mkdir()
    ws = workspace_service.register_workspace("Active WS", str(ws_dir))
    workspace_service.open_workspace(ws.id)

    assert workspace_service.manager.active_workspace is not None

    workspace_service.delete_workspace(ws.id)
    assert workspace_service.manager.active_workspace is None


def test_delete_not_found(workspace_service: WorkspaceService) -> None:
    from uuid import uuid4

    with pytest.raises(WorkspaceNotFoundError):
        workspace_service.delete_workspace(uuid4())


# ── Open Workspace ────────────────────────────────────────────────────────────


def test_open_workspace_returns_access(
    workspace_service: WorkspaceService, tmp_path: Path
) -> None:
    ws_dir = tmp_path / "open_ws"
    ws_dir.mkdir()
    (ws_dir / "paper.txt").write_text("contents", encoding="utf-8")

    ws = workspace_service.register_workspace("Open WS", str(ws_dir))
    opened_ws, file_access = workspace_service.open_workspace(ws.id)

    assert opened_ws.id == ws.id
    assert isinstance(file_access, ControlledFileAccess)
    assert file_access.root_path == ws_dir.resolve()

    # Access granted within workspace
    assert file_access.is_file("paper.txt")
    assert file_access.read_text("paper.txt") == "contents"

    # Manager state updated
    assert workspace_service.manager.active_workspace is not None
    assert workspace_service.manager.active_workspace.id == ws.id


def test_open_workspace_not_found(workspace_service: WorkspaceService) -> None:
    from uuid import uuid4

    with pytest.raises(WorkspaceNotFoundError):
        workspace_service.open_workspace(uuid4())
