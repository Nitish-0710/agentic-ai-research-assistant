from collections.abc import Generator
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from app.database.session import engine
from app.models.user import UserModel
from app.platform.workspace.domain import Workspace, WorkspaceStatus
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.workspace import WorkspaceCreate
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


def test_create_workspace_from_schema(db_session: Session) -> None:
    repo = WorkspaceRepository(db_session)
    create_dto = WorkspaceCreate(
        name="Quantum Computing Survey",
        root_path="/research/quantum",
    )

    created = repo.create(create_dto)

    assert created.id is not None
    assert created.name == "Quantum Computing Survey"
    assert created.root_path == "/research/quantum"
    assert created.status == WorkspaceStatus.INDEXING.value
    assert created.owner_id is None
    assert created.created_at is not None
    assert created.updated_at is not None


def test_create_workspace_from_domain(db_session: Session) -> None:
    repo = WorkspaceRepository(db_session)
    ws_id = uuid4()
    owner_id = uuid4()
    db_session.add(
        UserModel(
            id=owner_id,
            email=f"owner-{owner_id}@test.local",
            password_hash="test-password-hash",
        )
    )
    db_session.flush()
    now = datetime.now(UTC)

    domain_ws = Workspace(
        id=ws_id,
        name="Reinforcement Learning Optimization",
        root_path="/research/rl_opt",
        status=WorkspaceStatus.READY.value,
        created_at=now,
        updated_at=now,
        owner_id=owner_id,
    )

    created = repo.create(domain_ws)

    assert created.id == ws_id
    assert created.name == "Reinforcement Learning Optimization"
    assert created.root_path == "/research/rl_opt"
    assert created.status == "READY"
    assert created.owner_id == owner_id


def test_get_by_id(db_session: Session) -> None:
    repo = WorkspaceRepository(db_session)
    created = repo.create(
        WorkspaceCreate(
            name="NLP Transformers",
            root_path="/research/nlp",
        )
    )

    fetched = repo.get_by_id(created.id)
    assert fetched is not None
    assert fetched.id == created.id
    assert fetched.name == "NLP Transformers"

    missing = repo.get_by_id(uuid4())
    assert missing is None


def test_get_and_list_by_root_path(db_session: Session) -> None:
    repo = WorkspaceRepository(db_session)
    path = "/research/shared_directory"

    created = repo.create(
        WorkspaceCreate(
            name="Project A",
            root_path=path,
        )
    )

    single = repo.get_by_root_path(path)
    assert single is not None
    assert single.id == created.id

    matching = repo.list_by_root_path(path)
    assert len(matching) == 1
    assert matching[0].id == created.id

    missing = repo.get_by_root_path("/non/existent/path")
    assert missing is None


def test_root_path_is_non_unique(db_session: Session) -> None:
    """Verify that root_path does NOT enforce a UNIQUE constraint per TDD §51.6."""
    repo = WorkspaceRepository(db_session)
    path = "/research/multi_project_folder"

    ws1 = repo.create(WorkspaceCreate(name="Project 1", root_path=path))
    ws2 = repo.create(WorkspaceCreate(name="Project 2", root_path=path))

    assert ws1.id != ws2.id
    assert ws1.root_path == ws2.root_path

    all_in_path = repo.list_by_root_path(path)
    assert len(all_in_path) == 2


def test_list_for_user(db_session: Session) -> None:
    repo = WorkspaceRepository(db_session)
    user_a = uuid4()
    user_b = uuid4()

    db_session.add_all(
        [
            UserModel(
                id=user_a,
                email=f"user-a-{user_a}@test.local",
                password_hash="test-password-hash",
            ),
            UserModel(
                id=user_b,
                email=f"user-b-{user_b}@test.local",
                password_hash="test-password-hash",
            ),
        ]
    )
    db_session.flush()

    ws_a1 = repo.create(
        WorkspaceCreate(name="User A WS 1", root_path="/a/1"),
        owner_id=user_a,
    )
    ws_a2 = repo.create(
        WorkspaceCreate(name="User A WS 2", root_path="/a/2"),
        owner_id=user_a,
    )
    ws_b1 = repo.create(
        WorkspaceCreate(name="User B WS 1", root_path="/b/1"),
        owner_id=user_b,
    )

    user_a_workspaces = repo.list_for_user(user_a)
    assert len(user_a_workspaces) == 2
    user_a_ids = {ws.id for ws in user_a_workspaces}
    assert user_a_ids == {ws_a1.id, ws_a2.id}

    user_b_workspaces = repo.list_for_user(user_b)
    assert len(user_b_workspaces) == 1
    assert user_b_workspaces[0].id == ws_b1.id


def test_list_all(db_session: Session) -> None:
    repo = WorkspaceRepository(db_session)

    w1 = repo.create(WorkspaceCreate(name="Alpha", root_path="/alpha"))
    w2 = repo.create(WorkspaceCreate(name="Beta", root_path="/beta"))

    all_workspaces = repo.list_all()
    all_ids = {w.id for w in all_workspaces}
    assert w1.id in all_ids
    assert w2.id in all_ids


def test_update_workspace_name_and_status(db_session: Session) -> None:
    repo = WorkspaceRepository(db_session)
    created = repo.create(
        WorkspaceCreate(
            name="Initial Name",
            root_path="/research/immutable_path",
            status=WorkspaceStatus.INDEXING.value,
        )
    )

    updated = repo.update(
        workspace_id=created.id,
        name="Renamed Project",
        status=WorkspaceStatus.READY.value,
    )

    assert updated is not None
    assert updated.id == created.id
    assert updated.name == "Renamed Project"
    assert updated.status == "READY"
    # root_path remained unchanged
    assert updated.root_path == "/research/immutable_path"


def test_update_non_existent_workspace(db_session: Session) -> None:
    repo = WorkspaceRepository(db_session)
    result = repo.update(workspace_id=uuid4(), name="Ghost Project")
    assert result is None


def test_delete_workspace(db_session: Session) -> None:
    repo = WorkspaceRepository(db_session)
    created = repo.create(
        WorkspaceCreate(
            name="To Be Deleted",
            root_path="/delete/me",
        )
    )

    deleted = repo.delete(created.id)
    assert deleted is True

    fetched = repo.get_by_id(created.id)
    assert fetched is None


def test_delete_non_existent_workspace(db_session: Session) -> None:
    repo = WorkspaceRepository(db_session)
    deleted = repo.delete(uuid4())
    assert deleted is False


def test_auto_commit_false(db_session: Session) -> None:
    repo = WorkspaceRepository(db_session, auto_commit=False)
    created = repo.create(WorkspaceCreate(name="Flush Only", root_path="/flush/only"))
    assert created.id is not None

    fetched = repo.get_by_id(created.id)
    assert fetched is not None
    assert fetched.name == "Flush Only"
