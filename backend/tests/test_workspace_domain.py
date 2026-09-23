from datetime import UTC, datetime
from uuid import uuid4

from app.platform.workspace.domain import Workspace, WorkspaceStatus


def test_workspace_status_enum_values() -> None:
    assert WorkspaceStatus.INDEXING == "INDEXING"
    assert WorkspaceStatus.READY == "READY"
    assert WorkspaceStatus.INITIALIZING == "INITIALIZING"
    assert WorkspaceStatus.ERROR == "ERROR"


def test_workspace_domain_creation_and_fields() -> None:
    ws_id = uuid4()
    owner_id = uuid4()
    now = datetime.now(UTC)

    ws = Workspace(
        id=ws_id,
        name="Federated Learning Research",
        root_path="/projects/fed_learning",
        status=WorkspaceStatus.INDEXING.value,
        created_at=now,
        updated_at=now,
        owner_id=owner_id,
    )

    assert ws.id == ws_id
    assert ws.name == "Federated Learning Research"
    assert ws.root_path == "/projects/fed_learning"
    assert ws.status == "INDEXING"
    assert ws.created_at == now
    assert ws.updated_at == now
    assert ws.owner_id == owner_id


def test_workspace_domain_optional_owner_id() -> None:
    ws_id = uuid4()
    now = datetime.now(UTC)

    ws = Workspace(
        id=ws_id,
        name="Local Autonomous Project",
        root_path="/projects/local_project",
        status=WorkspaceStatus.READY.value,
        created_at=now,
        updated_at=now,
    )

    assert ws.owner_id is None
    assert ws.status == "READY"
