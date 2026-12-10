from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4
from unittest.mock import Mock

import pytest

from app.core.exceptions import AppException
from app.schemas.chunk import DocumentChunk
from app.schemas.document import DocumentResponse, DocumentStatus
from app.services.document_service import DocumentService
from app.services.vector_store_service import VectorStoreService


def create_document_service(
    tmp_path: Path,
    document_id: UUID,
    chunks: list[DocumentChunk],
) -> DocumentService:
    """Create a document service backed by temporary ChromaDB storage."""

    repository = Mock()
    repository.get.return_value = DocumentResponse(
        id=document_id,
        filename="test.pdf",
        content_type="application/pdf",
        file_size=1024,
        page_count=3,
        status=DocumentStatus.COMPLETED,
        created_at=datetime.now(UTC),
    )

    vector_store = VectorStoreService(
        persist_dir=tmp_path / "chroma",
        collection_name="test_chunks",
    )

    if chunks:
        embeddings = [[1.0, 0.0, 0.0] for _ in chunks]
        vector_store.add_chunks(chunks, embeddings)

    return DocumentService(
        repository=repository,
        upload_dir=tmp_path / "uploads",
        max_upload_size_bytes=20 * 1024 * 1024,
        chunk_size_words=500,
        chunk_overlap_words=75,
        embedding_service=Mock(),
        vector_store_service=vector_store,
    )


def create_chunks(document_id: UUID, count: int) -> list[DocumentChunk]:
    """Create sample chunks for testing."""

    return [
        DocumentChunk(
            chunk_id=f"{document_id}:{index}",
            document_id=document_id,
            chunk_index=index,
            page_number=(index // 2) + 1,
            text=f"Test content for chunk {index}.",
        )
        for index in range(count)
    ]


def test_get_document_chunks_returns_requested_page(
    tmp_path: Path,
) -> None:
    document_id = uuid4()
    chunks = create_chunks(document_id, 5)

    service = create_document_service(
        tmp_path,
        document_id,
        chunks,
    )

    result = service.get_document_chunks(
        document_id=document_id,
        page=2,
        page_size=2,
    )

    assert result.total == 5
    assert result.page == 2
    assert result.page_size == 2
    assert result.total_pages == 3

    assert [chunk.chunk_index for chunk in result.items] == [2, 3]

    assert result.has_next is True
    assert result.has_previous is True


def test_get_document_chunks_returns_first_page(
    tmp_path: Path,
) -> None:
    document_id = uuid4()
    chunks = create_chunks(document_id, 5)

    service = create_document_service(
        tmp_path,
        document_id,
        chunks,
    )

    result = service.get_document_chunks(
        document_id=document_id,
        page=1,
        page_size=2,
    )

    assert [chunk.chunk_index for chunk in result.items] == [0, 1]
    assert result.has_next is True
    assert result.has_previous is False


def test_get_document_chunks_returns_last_page(
    tmp_path: Path,
) -> None:
    document_id = uuid4()
    chunks = create_chunks(document_id, 5)

    service = create_document_service(
        tmp_path,
        document_id,
        chunks,
    )

    result = service.get_document_chunks(
        document_id=document_id,
        page=3,
        page_size=2,
    )

    assert [chunk.chunk_index for chunk in result.items] == [4]
    assert result.has_next is False
    assert result.has_previous is True


def test_get_document_chunks_returns_empty_result(
    tmp_path: Path,
) -> None:
    document_id = uuid4()

    service = create_document_service(
        tmp_path,
        document_id,
        [],
    )

    result = service.get_document_chunks(
        document_id=document_id,
        page=1,
        page_size=10,
    )

    assert result.items == []
    assert result.total == 0
    assert result.total_pages == 0
    assert result.has_next is False
    assert result.has_previous is False


def test_get_document_chunks_raises_for_missing_document(
    tmp_path: Path,
) -> None:
    document_id = uuid4()

    service = create_document_service(
        tmp_path,
        document_id,
        [],
    )

    service.repository.get.return_value = None

    with pytest.raises(AppException):
        service.get_document_chunks(
            document_id=document_id,
            page=1,
            page_size=10,
        )


def test_get_document_chunks_rejects_invalid_pagination(
    tmp_path: Path,
) -> None:
    document_id = uuid4()

    service = create_document_service(
        tmp_path,
        document_id,
        [],
    )

    with pytest.raises(ValueError):
        service.get_document_chunks(
            document_id=document_id,
            page=0,
            page_size=10,
        )

    with pytest.raises(ValueError):
        service.get_document_chunks(
            document_id=document_id,
            page=1,
            page_size=0,
        )
