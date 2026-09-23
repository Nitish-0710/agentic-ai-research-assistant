from collections.abc import Generator
from pathlib import Path
from uuid import uuid4

import pytest
from app.api.dependencies.database import get_db
from app.database.session import engine
from app.main import create_app
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    """Provide a real PostgreSQL session wrapped in a transaction rollback."""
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
def api_client(db_session: Session) -> Generator[TestClient, None, None]:
    """Provide a TestClient with get_db overridden to use the transactional
    db_session.
    """
    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def test_create_workspace_success(api_client: TestClient, tmp_path: Path) -> None:
    payload = {
        "name": "Federated Learning Research",
        "root_path": str(tmp_path),
    }

    response = api_client.post("/api/v1/workspaces", json=payload)

    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["name"] == "Federated Learning Research"
    assert data["root_path"] == str(tmp_path)
    assert data["status"] == "INDEXING"
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


def test_create_workspace_inaccessible_path(
    api_client: TestClient, tmp_path: Path
) -> None:
    non_existent = tmp_path / "does_not_exist"
    payload = {
        "name": "Invalid Workspace",
        "root_path": str(non_existent),
    }

    response = api_client.post("/api/v1/workspaces", json=payload)

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    data = response.json()
    assert data["error"]["code"] == "WORKSPACE_VALIDATION_ERROR"


def test_create_workspace_empty_name(api_client: TestClient, tmp_path: Path) -> None:
    payload = {
        "name": "   ",
        "root_path": str(tmp_path),
    }

    response = api_client.post("/api/v1/workspaces", json=payload)

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    data = response.json()
    assert data["error"]["code"] == "WORKSPACE_VALIDATION_ERROR"


def test_create_workspace_duplicate_directory_rejected(
    api_client: TestClient, tmp_path: Path
) -> None:
    payload = {
        "name": "Shared Lab Workspace",
        "root_path": str(tmp_path),
    }

    first_response = api_client.post("/api/v1/workspaces", json=payload)
    assert first_response.status_code == status.HTTP_201_CREATED

    duplicate_response = api_client.post("/api/v1/workspaces", json=payload)
    assert duplicate_response.status_code == status.HTTP_400_BAD_REQUEST
    data = duplicate_response.json()
    assert data["error"]["code"] == "WORKSPACE_VALIDATION_ERROR"


def test_create_workspace_schema_validation_error(api_client: TestClient) -> None:
    # Missing required root_path field
    payload = {"name": "Incomplete Workspace"}

    response = api_client.post("/api/v1/workspaces", json=payload)

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    data = response.json()
    assert data["error"]["code"] == "VALIDATION_ERROR"


def test_get_workspace_success(api_client: TestClient, tmp_path: Path) -> None:
    create_resp = api_client.post(
        "/api/v1/workspaces",
        json={"name": "Quantum Research", "root_path": str(tmp_path)},
    )
    workspace_id = create_resp.json()["id"]

    get_resp = api_client.get(f"/api/v1/workspaces/{workspace_id}")

    assert get_resp.status_code == status.HTTP_200_OK
    data = get_resp.json()
    assert data["id"] == workspace_id
    assert data["name"] == "Quantum Research"
    assert data["status"] == "INDEXING"


def test_get_workspace_not_found(api_client: TestClient) -> None:
    random_id = uuid4()

    response = api_client.get(f"/api/v1/workspaces/{random_id}")

    assert response.status_code == status.HTTP_404_NOT_FOUND
    data = response.json()
    assert data["error"]["code"] == "WORKSPACE_NOT_FOUND"


def test_get_workspace_invalid_uuid(api_client: TestClient) -> None:
    response = api_client.get("/api/v1/workspaces/not-a-valid-uuid")

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    data = response.json()
    assert data["error"]["code"] == "VALIDATION_ERROR"


def test_list_workspaces(api_client: TestClient, tmp_path: Path) -> None:
    dir1 = tmp_path / "ws1"
    dir2 = tmp_path / "ws2"
    dir1.mkdir()
    dir2.mkdir()

    api_client.post(
        "/api/v1/workspaces",
        json={"name": "Workspace 1", "root_path": str(dir1)},
    )
    api_client.post(
        "/api/v1/workspaces",
        json={"name": "Workspace 2", "root_path": str(dir2)},
    )

    response = api_client.get("/api/v1/workspaces")

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "items" in data
    assert isinstance(data["items"], list)
    names = [item["name"] for item in data["items"]]
    assert "Workspace 1" in names
    assert "Workspace 2" in names


def test_list_workspaces_filter_by_owner(
    api_client: TestClient, tmp_path: Path
) -> None:
    dir1 = tmp_path / "owner1_ws"
    dir2 = tmp_path / "owner2_ws"
    dir1.mkdir()
    dir2.mkdir()

    owner_1 = uuid4()
    owner_2 = uuid4()

    api_client.post(
        "/api/v1/workspaces",
        json={
            "name": "Owner 1 Workspace",
            "root_path": str(dir1),
            "owner_id": str(owner_1),
        },
    )
    api_client.post(
        "/api/v1/workspaces",
        json={
            "name": "Owner 2 Workspace",
            "root_path": str(dir2),
            "owner_id": str(owner_2),
        },
    )

    resp_1 = api_client.get(f"/api/v1/workspaces?owner_id={owner_1}")
    assert resp_1.status_code == status.HTTP_200_OK
    items_1 = resp_1.json()["items"]
    assert len(items_1) == 1
    assert items_1[0]["name"] == "Owner 1 Workspace"


def test_delete_workspace_success_and_preserves_disk(
    api_client: TestClient, tmp_path: Path
) -> None:
    test_file = tmp_path / "research_notes.txt"
    test_file.write_text("Important research data", encoding="utf-8")

    create_resp = api_client.post(
        "/api/v1/workspaces",
        json={"name": "Workspace To Delete", "root_path": str(tmp_path)},
    )
    workspace_id = create_resp.json()["id"]

    delete_resp = api_client.delete(f"/api/v1/workspaces/{workspace_id}")
    assert delete_resp.status_code == status.HTTP_204_NO_CONTENT
    assert not delete_resp.content  # 204 has no body

    get_resp = api_client.get(f"/api/v1/workspaces/{workspace_id}")
    assert get_resp.status_code == status.HTTP_404_NOT_FOUND

    # TDD §57.4: Deleting registration must NOT delete files on disk
    assert test_file.exists()
    assert test_file.read_text(encoding="utf-8") == "Important research data"


def test_delete_workspace_not_found(api_client: TestClient) -> None:
    random_id = uuid4()

    response = api_client.delete(f"/api/v1/workspaces/{random_id}")

    assert response.status_code == status.HTTP_404_NOT_FOUND
    data = response.json()
    assert data["error"]["code"] == "WORKSPACE_NOT_FOUND"


def test_delete_workspace_invalid_uuid(api_client: TestClient) -> None:
    response = api_client.delete("/api/v1/workspaces/invalid-uuid")

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    data = response.json()
    assert data["error"]["code"] == "VALIDATION_ERROR"


def test_health_routes_regression(api_client: TestClient) -> None:
    health_resp = api_client.get("/api/v1/health")
    assert health_resp.status_code == status.HTTP_200_OK
    assert health_resp.json() == {"status": "ok"}

    readiness_resp = api_client.get("/api/v1/health/readiness")
    assert readiness_resp.status_code == status.HTTP_200_OK
    assert readiness_resp.json() == {"status": "ready"}
