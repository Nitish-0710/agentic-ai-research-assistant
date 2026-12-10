from pathlib import Path
from typing import Any

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings

settings = get_settings()
is_sqlite = settings.database_url.startswith("sqlite")

if is_sqlite and settings.database_url != "sqlite:///:memory:":
    db_path_str = settings.database_url.replace("sqlite:///", "", 1)
    if db_path_str:
        Path(db_path_str).parent.mkdir(parents=True, exist_ok=True)

connect_args: dict[str, Any] = (
    {"check_same_thread": False} if is_sqlite else {"connect_timeout": 5}
)

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    connect_args=connect_args,
)

if is_sqlite:
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection: Any, _connection_record: Any) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


def init_embedded_db() -> None:
    """Create tables and seed a default local user when running with embedded SQLite."""
    if not is_sqlite:
        return

    import app.models  # noqa: F401
    from app.core.security import hash_password
    from app.database.base import Base
    from app.models.user import UserModel

    Base.metadata.create_all(bind=engine)

    session = SessionLocal()
    try:
        if session.query(UserModel).first() is None:
            default_user = UserModel(
                email="testuser@example.com",
                password_hash=hash_password("ValidPassword123"),
                is_active=True,
            )
            session.add(default_user)
            session.commit()
    finally:
        session.close()
