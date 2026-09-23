from app.api.dependencies.database import get_db
from app.main import create_app
from fastapi.testclient import TestClient


def test_application_can_be_created() -> None:
    app = create_app()

    assert app.title == "Agentic AI Research Assistant"


def test_health_endpoint_returns_ok(client) -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_endpoint_uses_database_dependency() -> None:
    class FakeSession:
        def execute(self, statement) -> None:
            assert str(statement) == "SELECT 1"

    def override_get_db():
        yield FakeSession()

    app = create_app()
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        response = client.get("/api/v1/health/readiness")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}
