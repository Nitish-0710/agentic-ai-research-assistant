import os
import socket
import tempfile
from collections.abc import Generator
from pathlib import Path

# Tests must not depend on, or touch, anything on the developer's machine.
# These are set before any app module is imported, because settings and the
# database engine are built at import time.
_TEST_DATA_DIR = Path(tempfile.mkdtemp(prefix="agentic-tests-"))
os.environ.update(
    APP_DATA_DIR=str(_TEST_DATA_DIR),
    # Set TEST_DATABASE_URL to run against a disposable PostgreSQL database.
    DATABASE_URL=os.getenv("TEST_DATABASE_URL")
    or f"sqlite:///{(_TEST_DATA_DIR / 'test.db').as_posix()}",
    RESEARCH_WORKSPACE_ROOT=str(_TEST_DATA_DIR / "research-workspace"),
    CHROMA_PERSIST_DIRECTORY=str(_TEST_DATA_DIR / "chroma"),
    OLLAMA_BASE_URL="http://127.0.0.1:9",
    HF_HUB_OFFLINE="1",
)

_real_connect = socket.socket.connect
_LOOPBACK = {"127.0.0.1", "::1", "localhost"}
_LOCAL_SERVICE_PORTS = {11434}


def _guarded_connect(sock: socket.socket, address):
    if isinstance(address, tuple):
        host, port = address[0], address[1]
        if host not in _LOOPBACK or port in _LOCAL_SERVICE_PORTS:
            raise ConnectionRefusedError(f"Tests may not connect to {host}:{port}")
    return _real_connect(sock, address)


socket.socket.connect = _guarded_connect

import pytest  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.database.session import engine, init_embedded_db, is_sqlite  # noqa: E402
from app.main import create_app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, event  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

init_embedded_db()


def _savepoint_engine():
    """An engine whose transactions tests can roll back.

    Separate from the app engine, so the app's SQLite behaviour is unchanged.
    """
    if not is_sqlite:
        return engine
    test_engine = create_engine(engine.url, connect_args={"check_same_thread": False})

    # https://docs.sqlalchemy.org/en/20/dialects/sqlite.html#pysqlite-serializable
    @event.listens_for(test_engine, "connect")
    def _configure(dbapi_connection, _record) -> None:
        dbapi_connection.isolation_level = None
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    @event.listens_for(test_engine, "begin")
    def _emit_begin(connection) -> None:
        connection.exec_driver_sql("BEGIN")

    return test_engine


_rollback_engine = _savepoint_engine()


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    """A database session whose changes are rolled back after the test."""
    connection = _rollback_engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture(autouse=True)
def clear_settings_cache() -> Generator[None, None, None]:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())
