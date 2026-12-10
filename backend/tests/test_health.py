from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.exceptions import AppException
from app.main import create_app


def create_test_settings(tmp_path) -> Settings:
    """Create isolated settings for testing."""

    return Settings(
        database_path=tmp_path / "test.db",
        upload_dir=tmp_path / "uploads",
    )


def test_health_check_returns_healthy_status(tmp_path) -> None:
    """Verify that the health endpoint returns a healthy response."""

    application = create_app(create_test_settings(tmp_path))

    with TestClient(application) as client:
        response = client.get("/api/v1/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"
    assert data["application"] == "Document Intelligence RAG"
    assert data["version"] == "0.1.0"


def test_health_check_preserves_request_id(tmp_path) -> None:
    """Verify that the response preserves the incoming request ID."""

    application = create_app(create_test_settings(tmp_path))

    with TestClient(application) as client:
        response = client.get(
            "/api/v1/health",
            headers={"X-Request-ID": "test-request-123"},
        )

    assert response.status_code == 200
    assert response.headers["x-request-id"] == "test-request-123"


def test_application_exception_returns_standard_error(tmp_path) -> None:
    """Verify that application exceptions use the standard error format."""

    application = create_app(create_test_settings(tmp_path))

    @application.get("/test-error")
    def raise_test_exception() -> None:
        raise AppException(
            "Only PDF documents are supported.",
            code="UNSUPPORTED_FILE_TYPE",
            status_code=415,
        )

    with TestClient(application) as client:
        response = client.get("/test-error")

    assert response.status_code == 415
    assert response.json() == {
        "error": {
            "code": "UNSUPPORTED_FILE_TYPE",
            "message": "Only PDF documents are supported.",
        }
    }
