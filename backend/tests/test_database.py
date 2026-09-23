from app.api.dependencies.database import get_db
from app.database.base import Base
from app.database.session import SessionLocal, engine


def test_database_metadata_is_available() -> None:
    assert Base.metadata is not None


def test_database_session_dependency_closes_session(monkeypatch) -> None:
    closed = False

    class FakeSession:
        def close(self) -> None:
            nonlocal closed
            closed = True

    monkeypatch.setattr("app.api.dependencies.database.SessionLocal", FakeSession)

    dependency = get_db()
    session = next(dependency)

    assert isinstance(session, FakeSession)

    try:
        next(dependency)
    except StopIteration:
        pass

    assert closed is True


def test_session_factory_is_bound_to_configured_engine() -> None:
    assert SessionLocal.kw["bind"] is engine
