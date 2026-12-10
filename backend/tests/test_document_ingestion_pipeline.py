from pathlib import Path
from unittest.mock import MagicMock
from uuid import UUID

import pytest
from app.core.exceptions import AppException

from app.schemas.document import PageContent
from app.services import document_service as document_service_module
from app.services.document_service import DocumentService


@pytest.fixture
def ingestion_dependencies(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> dict[str, object]:
    repository = MagicMock()
    embedding_service = MagicMock()
    vector_store_service = MagicMock()

    pages = [
        PageContent(
            page_number=1,
            text="This is a sample document used to test PDF ingestion.",
        ),
        PageContent(
            page_number=2,
            text="This is the second page of the sample document.",
        ),
    ]

    monkeypatch.setattr(
        document_service_module,
        "extract_pdf_text",
        lambda content: pages,
    )

    embedding_service.embed_texts.return_value = [
        [0.1, 0.2, 0.3],
        [0.4, 0.5, 0.6],
    ]

    service = DocumentService(
        repository=repository,
        upload_dir=tmp_path / "uploads",
        max_upload_size_bytes=20 * 1024 * 1024,
        chunk_size_words=500,
        chunk_overlap_words=75,
        embedding_service=embedding_service,
        vector_store_service=vector_store_service,
    )

    return {
        "service": service,
        "repository": repository,
        "embedding_service": embedding_service,
        "vector_store_service": vector_store_service,
        "upload_dir": tmp_path / "uploads",
    }


def test_upload_processes_and_stores_document(
    ingestion_dependencies: dict[str, object],
) -> None:
    service = ingestion_dependencies["service"]
    repository = ingestion_dependencies["repository"]
    embedding_service = ingestion_dependencies["embedding_service"]
    vector_store_service = ingestion_dependencies["vector_store_service"]
    upload_dir = ingestion_dependencies["upload_dir"]

    assert isinstance(service, DocumentService)
    assert isinstance(upload_dir, Path)

    document = service.upload(
        filename="sample.pdf",
        file_content=b"%PDF-fake-content",
    )

    assert document.filename == "sample.pdf"
    assert document.page_count == 2

    embedding_service.embed_texts.assert_called_once()
    vector_store_service.add_chunks.assert_called_once()
    repository.create.assert_called_once()

    stored_file = upload_dir / f"{document.id}.pdf"
    assert stored_file.exists()
    assert stored_file.read_bytes() == b"%PDF-fake-content"


def test_upload_rolls_back_when_vector_storage_fails(
    ingestion_dependencies: dict[str, object],
) -> None:
    service = ingestion_dependencies["service"]
    repository = ingestion_dependencies["repository"]
    vector_store_service = ingestion_dependencies["vector_store_service"]
    upload_dir = ingestion_dependencies["upload_dir"]

    assert isinstance(service, DocumentService)
    assert isinstance(upload_dir, Path)

    vector_store_service.add_chunks.side_effect = RuntimeError(
        "Simulated vector storage failure"
    )

    with pytest.raises(RuntimeError, match="vector storage failure"):
        service.upload(
            filename="sample.pdf",
            file_content=b"%PDF-fake-content",
        )

    repository.create.assert_not_called()
    vector_store_service.delete_document.assert_called_once()

    assert list(upload_dir.glob("*.pdf")) == []


def test_upload_rolls_back_when_metadata_storage_fails(
    ingestion_dependencies: dict[str, object],
) -> None:
    service = ingestion_dependencies["service"]
    repository = ingestion_dependencies["repository"]
    vector_store_service = ingestion_dependencies["vector_store_service"]
    upload_dir = ingestion_dependencies["upload_dir"]

    assert isinstance(service, DocumentService)
    assert isinstance(upload_dir, Path)

    repository.create.side_effect = RuntimeError("Simulated database failure")

    with pytest.raises(RuntimeError, match="database failure"):
        service.upload(
            filename="sample.pdf",
            file_content=b"%PDF-fake-content",
        )

    repository.delete.assert_called_once()
    vector_store_service.add_chunks.assert_called_once()
    vector_store_service.delete_document.assert_called_once()

    assert list(upload_dir.glob("*.pdf")) == []


def test_upload_rejects_unsupported_file_before_processing(
    ingestion_dependencies: dict[str, object],
) -> None:
    service = ingestion_dependencies["service"]
    embedding_service = ingestion_dependencies["embedding_service"]
    vector_store_service = ingestion_dependencies["vector_store_service"]

    assert isinstance(service, DocumentService)

    with pytest.raises(AppException):
        service.upload(
            filename="sample.txt",
            file_content=b"not a PDF",
        )

    embedding_service.embed_texts.assert_not_called()
    vector_store_service.add_chunks.assert_not_called()


def test_upload_does_not_store_vectors_when_document_has_no_chunks(
    ingestion_dependencies: dict[str, object],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    service = ingestion_dependencies["service"]
    embedding_service = ingestion_dependencies["embedding_service"]
    vector_store_service = ingestion_dependencies["vector_store_service"]

    assert isinstance(service, DocumentService)

    monkeypatch.setattr(
        document_service_module,
        "extract_pdf_text",
        lambda content: [
            PageContent(page_number=1, text="   "),
        ],
    )

    embedding_service.embed_texts.return_value = []

    document = service.upload(
        filename="empty-text.pdf",
        file_content=b"%PDF-fake-content",
    )

    assert document.page_count == 1
    embedding_service.embed_texts.assert_called_once_with([])
    vector_store_service.add_chunks.assert_not_called()
