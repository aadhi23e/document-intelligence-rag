# from collections.abc import Generator
from collections.abc import Iterator

import pymupdf
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def create_test_pdf() -> bytes:
    """Generate a valid PDF for API tests."""

    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), "Document intelligence test content.")

    content = document.tobytes()
    document.close()

    return content


@pytest.fixture
def client(tmp_path) -> Iterator[TestClient]:
    """Create an isolated test application."""

    settings = Settings(
        database_path=tmp_path / "test.db",
        upload_dir=tmp_path / "uploads",
        max_upload_size_bytes=1024 * 1024,
    )

    application = create_app(settings)

    with TestClient(application) as test_client:
        yield test_client


def test_upload_pdf(client: TestClient) -> None:
    response = client.post(
        "/api/v1/documents/upload",
        files={
            "file": (
                "sample.pdf",
                create_test_pdf(),
                "application/pdf",
            )
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["filename"] == "sample.pdf"
    assert data["content_type"] == "application/pdf"
    assert data["page_count"] == 1
    assert data["status"] == "completed"
    assert data["id"]


def test_list_documents(client: TestClient) -> None:
    client.post(
        "/api/v1/documents/upload",
        files={
            "file": (
                "sample.pdf",
                create_test_pdf(),
                "application/pdf",
            )
        },
    )

    response = client.get("/api/v1/documents")

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_get_document_pages(client: TestClient) -> None:
    upload_response = client.post(
        "/api/v1/documents/upload",
        files={
            "file": (
                "sample.pdf",
                create_test_pdf(),
                "application/pdf",
            )
        },
    )

    document_id = upload_response.json()["id"]

    response = client.get(f"/api/v1/documents/{document_id}/pages")

    assert response.status_code == 200
    assert response.json()[0]["page_number"] == 1
    assert "Document intelligence test content." in (response.json()[0]["text"])


def test_get_nonexistent_document(client: TestClient) -> None:
    response = client.get("/api/v1/documents/00000000-0000-0000-0000-000000000001")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "DOCUMENT_NOT_FOUND"


def test_reject_non_pdf_file(client: TestClient) -> None:
    response = client.post(
        "/api/v1/documents/upload",
        files={
            "file": (
                "sample.txt",
                b"Not a PDF",
                "text/plain",
            )
        },
    )

    assert response.status_code == 415
    assert response.json()["error"]["code"] == ("UNSUPPORTED_FILE_TYPE")


def test_reject_invalid_pdf(client: TestClient) -> None:
    response = client.post(
        "/api/v1/documents/upload",
        files={
            "file": (
                "invalid.pdf",
                b"This is not a PDF",
                "application/pdf",
            )
        },
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_PDF"


def test_delete_document(client: TestClient) -> None:
    upload_response = client.post(
        "/api/v1/documents/upload",
        files={
            "file": (
                "sample.pdf",
                create_test_pdf(),
                "application/pdf",
            )
        },
    )

    document_id = upload_response.json()["id"]

    response = client.delete(f"/api/v1/documents/{document_id}")

    assert response.status_code == 204

    get_response = client.get(f"/api/v1/documents/{document_id}")

    assert get_response.status_code == 404


def test_reject_oversized_file(client: TestClient) -> None:
    response = client.post(
        "/api/v1/documents/upload",
        files={
            "file": (
                "large.pdf",
                b"x" * (1024 * 1024 + 1),
                "application/pdf",
            )
        },
    )

    assert response.status_code == 413
    assert response.json()["error"]["code"] == "FILE_TOO_LARGE"
