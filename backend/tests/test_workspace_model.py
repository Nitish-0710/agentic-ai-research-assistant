from datetime import UTC, datetime
from uuid import uuid4

from app.models.workspace import WorkspaceModel
from app.platform.workspace.domain import Workspace, WorkspaceStatus
from sqlalchemy import inspect


def test_workspace_model_table_metadata() -> None:
    mapper = inspect(WorkspaceModel)
    assert mapper.persist_selectable.name == "workspaces"

    columns = {c.name: c for c in mapper.columns}
    assert "id" in columns
    assert "owner_id" in columns
    assert "name" in columns
    assert "root_path" in columns
    assert "status" in columns
    assert "created_at" in columns
    assert "updated_at" in columns

    assert columns["id"].primary_key is True
    assert columns["owner_id"].nullable is True
    assert columns["name"].nullable is False
    assert columns["root_path"].nullable is False
    assert columns["status"].nullable is False
    assert columns["created_at"].nullable is False
    assert columns["updated_at"].nullable is False


def test_workspace_model_to_domain_mapping() -> None:
    ws_id = uuid4()
    owner_id = uuid4()
    now = datetime.now(UTC)

    model = WorkspaceModel(
        id=ws_id,
        owner_id=owner_id,
        name="Graph Neural Networks Research",
        root_path="/research/gnn",
        status=WorkspaceStatus.INDEXING.value,
        created_at=now,
        updated_at=now,
    )

    domain = model.to_domain()
    assert isinstance(domain, Workspace)
    assert domain.id == ws_id
    assert domain.owner_id == owner_id
    assert domain.name == "Graph Neural Networks Research"
    assert domain.root_path == "/research/gnn"
    assert domain.status == "INDEXING"
    assert domain.created_at == now
    assert domain.updated_at == now


def test_workspace_model_from_domain_mapping() -> None:
    ws_id = uuid4()
    owner_id = uuid4()
    now = datetime.now(UTC)

    domain = Workspace(
        id=ws_id,
        name="Bioinformatics Pipeline",
        root_path="/research/bio",
        status=WorkspaceStatus.READY.value,
        created_at=now,
        updated_at=now,
        owner_id=owner_id,
    )

    model = WorkspaceModel.from_domain(domain)
    assert isinstance(model, WorkspaceModel)
    assert model.id == ws_id
    assert model.owner_id == owner_id
    assert model.name == "Bioinformatics Pipeline"
    assert model.root_path == "/research/bio"
    assert model.status == "READY"
    assert model.created_at == now
    assert model.updated_at == now
