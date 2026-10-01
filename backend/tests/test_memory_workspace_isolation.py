from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.base import Base
from app.models.conversation_memory import ConversationMemoryModel
from app.models.project_memory import ProjectMemoryModel
from app.platform.memory.service import MemoryService
from app.repositories.conversation_memory_repository import ConversationMemoryRepository
from app.repositories.project_memory_repository import ProjectMemoryRepository


@pytest.fixture
def db_session() -> Session:
    """Provide an in-memory SQLite database session for repository isolation testing."""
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


# ------------------------------------------------------------------ #
# ProjectMemoryRepository Workspace Scoping Tests                   #
# ------------------------------------------------------------------ #


def test_project_memory_get_by_id_cross_workspace_isolation(db_session: Session) -> None:
    """Verify that get_by_id returns None when attempting to access a memory using a different workspace_id."""
    ws_a = uuid4()
    ws_b = uuid4()

    repo = ProjectMemoryRepository(db_session)
    memory = repo.create_or_update(
        workspace_id=ws_a,
        key="key_1",
        content="Content for Workspace A",
    )

    # 1. Attempt get_by_id using workspace B -> returns None
    result_b = repo.get_by_id(memory.id, ws_b)
    assert result_b is None

    # 2. Attempt get_by_id using workspace A -> returns matching model
    result_a = repo.get_by_id(memory.id, ws_a)
    assert result_a is not None
    assert result_a.id == memory.id
    assert result_a.content == "Content for Workspace A"


def test_project_memory_update_status_cross_workspace_isolation(db_session: Session) -> None:
    """Verify that update_status does not modify a record if the provided workspace_id does not match."""
    ws_a = uuid4()
    ws_b = uuid4()

    repo = ProjectMemoryRepository(db_session)
    memory = repo.create_or_update(
        workspace_id=ws_a,
        key="key_2",
        content="Content for Workspace A",
        status="ACTIVE",
    )

    # 1. Attempt update_status using workspace B -> returns None (no-op)
    result_b = repo.update_status(memory.id, ws_b, "ARCHIVED")
    assert result_b is None

    # Verify database record remains ACTIVE
    fetched = repo.get_by_id(memory.id, ws_a)
    assert fetched is not None
    assert fetched.status == "ACTIVE"

    # 2. Attempt update_status using workspace A -> status is updated to ARCHIVED
    result_a = repo.update_status(memory.id, ws_a, "ARCHIVED")
    assert result_a is not None
    assert result_a.status == "ARCHIVED"


def test_project_memory_delete_cross_workspace_isolation(db_session: Session) -> None:
    """Verify that delete returns False and does not delete a record when called with a different workspace_id."""
    ws_a = uuid4()
    ws_b = uuid4()

    repo = ProjectMemoryRepository(db_session)
    memory = repo.create_or_update(
        workspace_id=ws_a,
        key="key_3",
        content="Content for Workspace A",
    )

    # 1. Attempt delete using workspace B -> returns False, record is preserved
    deleted_b = repo.delete(memory.id, ws_b)
    assert deleted_b is False

    # Verify record still exists in workspace A
    fetched = repo.get_by_id(memory.id, ws_a)
    assert fetched is not None

    # 2. Attempt delete using workspace A -> returns True, record deleted
    deleted_a = repo.delete(memory.id, ws_a)
    assert deleted_a is True
    assert repo.get_by_id(memory.id, ws_a) is None


# ------------------------------------------------------------------ #
# ConversationMemoryRepository Workspace Scoping Tests              #
# ------------------------------------------------------------------ #


def test_conversation_memory_update_status_cross_workspace_isolation(
    db_session: Session,
) -> None:
    """Verify that ConversationMemoryRepository.update_status does not modify records from another workspace."""
    ws_a = uuid4()
    ws_b = uuid4()

    conv_repo = ConversationMemoryRepository(db_session)
    msg = conv_repo.add_message(
        workspace_id=ws_a,
        conversation_id="conv_100",
        sender="user",
        message="Hello from Workspace A",
        status="ACTIVE",
    )

    # 1. Attempt update_status using workspace B -> returns None, record unchanged
    res_b = conv_repo.update_status(msg.id, ws_b, "ARCHIVED")
    assert res_b is None

    # Verify message in workspace A remains ACTIVE
    history_a = conv_repo.get_conversation_history(ws_a, "conv_100")
    assert len(history_a) == 1
    assert history_a[0].status == "ACTIVE"

    # 2. Attempt update_status using workspace A -> returns updated model
    res_a = conv_repo.update_status(msg.id, ws_a, "ARCHIVED")
    assert res_a is not None
    assert res_a.status == "ARCHIVED"


# ------------------------------------------------------------------ #
# MemoryService Forwarding Integration Tests                         #
# ------------------------------------------------------------------ #


def test_memory_service_archive_project_memory_workspace_scoping(
    db_session: Session,
) -> None:
    """Verify that MemoryService.archive_project_memory operates strictly within the target workspace."""
    ws_a = uuid4()
    ws_b = uuid4()

    service = MemoryService(session=db_session)
    service.store_project_memory(
        workspace_id=ws_a,
        key="shared_key",
        content="Data A",
        status="ACTIVE",
    )

    # Attempt to archive key under workspace B -> returns False because key_1 in ws_b does not exist
    archived_b = service.archive_project_memory(ws_b, "shared_key")
    assert archived_b is False

    # Verify key in workspace A remains ACTIVE
    mem_a = service.get_project_memory(ws_a, "shared_key")
    assert mem_a is not None
    assert mem_a["status"] == "ACTIVE"

    # Archive key under workspace A -> returns True
    archived_a = service.archive_project_memory(ws_a, "shared_key")
    assert archived_a is True
    mem_a_archived = service.get_project_memory(ws_a, "shared_key")
    assert mem_a_archived is not None
    assert mem_a_archived["status"] == "ARCHIVED"
