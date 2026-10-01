from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from app.api.dependencies.database import get_db
from app.core.security import create_access_token, hash_password, verify_password
from app.main import create_app
from app.models.user import UserModel
from app.models.workspace import WorkspaceModel
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session


@pytest.fixture
def db_session() -> Session:
    """Mock/transactional DB session helper for unit testing security and services."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from app.database.base import Base

    from sqlalchemy.pool import StaticPool

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionClass = sessionmaker(bind=engine)
    session = SessionClass()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def api_client(db_session: Session) -> TestClient:
    """Provide a TestClient with get_db overridden to use db_session."""
    app = create_app()

    def override_get_db() -> Session:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


# ------------------------------------------------------------------ #
# Security & Hashing Tests                                           #
# ------------------------------------------------------------------ #


def test_password_hashing_does_not_store_plaintext() -> None:
    raw_password = "SecretPassword123!"
    hashed = hash_password(raw_password)

    assert hashed != raw_password
    assert "SecretPassword123!" not in hashed


def test_valid_password_verification() -> None:
    raw_password = "MySecurePassword"
    hashed = hash_password(raw_password)

    assert verify_password(raw_password, hashed) is True


def test_invalid_password_verification() -> None:
    raw_password = "CorrectPassword"
    hashed = hash_password(raw_password)

    assert verify_password("WrongPassword", hashed) is False
    assert verify_password("", hashed) is False


# ------------------------------------------------------------------ #
# Login & Token API Tests                                            #
# ------------------------------------------------------------------ #


def test_valid_login(api_client: TestClient, db_session: Session) -> None:
    user = UserModel(
        email="testuser@example.com",
        password_hash=hash_password("ValidPassword123"),
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()

    response = api_client.post(
        "/api/v1/auth/login",
        json={"email": "testuser@example.com", "password": "ValidPassword123"},
    )

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_invalid_login_returns_401(api_client: TestClient, db_session: Session) -> None:
    user = UserModel(
        email="existing@example.com",
        password_hash=hash_password("RealPassword"),
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()

    # Wrong password
    resp1 = api_client.post(
        "/api/v1/auth/login",
        json={"email": "existing@example.com", "password": "WrongPassword"},
    )
    assert resp1.status_code == status.HTTP_401_UNAUTHORIZED

    # Non-existent user
    resp2 = api_client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "RealPassword"},
    )
    assert resp2.status_code == status.HTTP_401_UNAUTHORIZED


def test_missing_token_returns_401(api_client: TestClient) -> None:
    response = api_client.get("/api/v1/workspaces")
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_invalid_token_returns_401(api_client: TestClient) -> None:
    headers = {"Authorization": "Bearer invalid.garbage.token"}
    response = api_client.get("/api/v1/workspaces", headers=headers)
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_expired_token_returns_401(api_client: TestClient, db_session: Session) -> None:
    user = UserModel(
        email="user_expired@example.com",
        password_hash=hash_password("password"),
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()

    expired_token = create_access_token(
        {"sub": str(user.id), "email": user.email},
        expires_delta=timedelta(seconds=-3600),
    )
    headers = {"Authorization": f"Bearer {expired_token}"}

    response = api_client.get("/api/v1/workspaces", headers=headers)
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ------------------------------------------------------------------ #
# Authorization & Workspace Ownership Tests                         #
# ------------------------------------------------------------------ #


def test_authenticated_user_can_create_workspace(
    api_client: TestClient, db_session: Session, tmp_path: Path
) -> None:
    user = UserModel(
        email="owner@example.com",
        password_hash=hash_password("password"),
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()

    token = create_access_token({"sub": str(user.id), "email": user.email})
    headers = {"Authorization": f"Bearer {token}"}

    payload = {"name": "User Workspace", "root_path": str(tmp_path)}
    response = api_client.post("/api/v1/workspaces", json=payload, headers=headers)

    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["name"] == "User Workspace"
    assert data["owner_id"] == str(user.id)


def test_workspace_owner_is_derived_from_authenticated_identity(
    api_client: TestClient, db_session: Session, tmp_path: Path
) -> None:
    user = UserModel(
        email="derived_owner@example.com",
        password_hash=hash_password("password"),
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()

    token = create_access_token({"sub": str(user.id), "email": user.email})
    headers = {"Authorization": f"Bearer {token}"}

    # Spoofed owner_id in client payload must be ignored/removed by schema
    spoofed_uuid = str(uuid4())
    payload = {
        "name": "Derived Owner WS",
        "root_path": str(tmp_path),
        "owner_id": spoofed_uuid,
    }
    response = api_client.post("/api/v1/workspaces", json=payload, headers=headers)

    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["owner_id"] == str(user.id)
    assert data["owner_id"] != spoofed_uuid


def test_authenticated_user_can_list_only_their_own_workspaces(
    api_client: TestClient, db_session: Session, tmp_path: Path
) -> None:
    user_a = UserModel(
        email="usera@example.com", password_hash=hash_password("pass"), is_active=True
    )
    user_b = UserModel(
        email="userb@example.com", password_hash=hash_password("pass"), is_active=True
    )
    db_session.add_all([user_a, user_b])
    db_session.commit()

    dir_a = tmp_path / "ws_a"
    dir_b = tmp_path / "ws_b"
    dir_a.mkdir()
    dir_b.mkdir()

    ws_a = WorkspaceModel(
        name="WS A", root_path=str(dir_a), owner_id=user_a.id, status="INDEXING"
    )
    ws_b = WorkspaceModel(
        name="WS B", root_path=str(dir_b), owner_id=user_b.id, status="INDEXING"
    )
    db_session.add_all([ws_a, ws_b])
    db_session.commit()

    token_a = create_access_token({"sub": str(user_a.id), "email": user_a.email})
    headers_a = {"Authorization": f"Bearer {token_a}"}

    response = api_client.get("/api/v1/workspaces", headers=headers_a)
    assert response.status_code == status.HTTP_200_OK
    items = response.json()["items"]
    assert len(items) == 1
    assert items[0]["name"] == "WS A"
    assert items[0]["owner_id"] == str(user_a.id)


def test_authenticated_user_receives_403_when_accessing_another_users_workspace(
    api_client: TestClient, db_session: Session, tmp_path: Path
) -> None:
    user_a = UserModel(
        email="usera2@example.com", password_hash=hash_password("pass"), is_active=True
    )
    user_b = UserModel(
        email="userb2@example.com", password_hash=hash_password("pass"), is_active=True
    )
    db_session.add_all([user_a, user_b])
    db_session.commit()

    ws_b = WorkspaceModel(
        name="WS Owned By B",
        root_path=str(tmp_path),
        owner_id=user_b.id,
        status="INDEXING",
    )
    db_session.add(ws_b)
    db_session.commit()

    token_a = create_access_token({"sub": str(user_a.id), "email": user_a.email})
    headers_a = {"Authorization": f"Bearer {token_a}"}

    response = api_client.get(f"/api/v1/workspaces/{ws_b.id}", headers=headers_a)
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_authenticated_user_receives_403_when_deleting_another_users_workspace(
    api_client: TestClient, db_session: Session, tmp_path: Path
) -> None:
    user_a = UserModel(
        email="usera3@example.com", password_hash=hash_password("pass"), is_active=True
    )
    user_b = UserModel(
        email="userb3@example.com", password_hash=hash_password("pass"), is_active=True
    )
    db_session.add_all([user_a, user_b])
    db_session.commit()

    ws_b = WorkspaceModel(
        name="WS Owned By B To Delete",
        root_path=str(tmp_path),
        owner_id=user_b.id,
        status="INDEXING",
    )
    db_session.add(ws_b)
    db_session.commit()

    token_a = create_access_token({"sub": str(user_a.id), "email": user_a.email})
    headers_a = {"Authorization": f"Bearer {token_a}"}

    response = api_client.delete(f"/api/v1/workspaces/{ws_b.id}", headers=headers_a)
    assert response.status_code == status.HTTP_403_FORBIDDEN
