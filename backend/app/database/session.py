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
    """Create tables when running with embedded SQLite.

    No account is created here: the first person to open the app makes their own.
    """
    if not is_sqlite:
        return

    import app.models  # noqa: F401
    from app.database.base import Base

    Base.metadata.create_all(bind=engine)
