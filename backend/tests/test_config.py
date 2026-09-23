from app.core.config import get_settings


def test_settings_load_from_environment(monkeypatch) -> None:
    monkeypatch.setenv("APP_ENV", "testing")
    monkeypatch.setenv("BACKEND_PORT", "9001")
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg://test_user:test_password@localhost:5432/test_db",
    )

    settings = get_settings()

    assert settings.app_env == "testing"
    assert settings.backend_port == 9001
    assert settings.database_url.startswith("postgresql+psycopg://")
