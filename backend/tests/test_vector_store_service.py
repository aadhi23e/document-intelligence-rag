from uuid import uuid4

import pytest

from app.schemas.chunk import DocumentChunk
from app.services.vector_store_service import VectorStoreService


@pytest.fixture
def vector_store(tmp_path) -> VectorStoreService:
    """Create an isolated persistent vector store."""

    return VectorStoreService(
        persist_dir=tmp_path / "chroma",
        collection_name="test_chunks",
    )


def create_chunks(document_id=None) -> list[DocumentChunk]:
    """Create sample chunks for testing."""

    document_id = document_id or uuid4()

    return [
        DocumentChunk(
            chunk_id=f"{document_id}:0",
            document_id=document_id,
            chunk_index=0,
            page_number=1,
            text="Document intelligence uses semantic search.",
        ),
        DocumentChunk(
            chunk_id=f"{document_id}:1",
            document_id=document_id,
            chunk_index=1,
            page_number=2,
            text="Embeddings represent text as numerical vectors.",
        ),
    ]


def test_add_chunks(vector_store: VectorStoreService) -> None:
    chunks = create_chunks()

    embeddings = [
        [0.1, 0.2, 0.3],
        [0.4, 0.5, 0.6],
    ]

    vector_store.add_chunks(chunks, embeddings)

    assert vector_store.count() == 2


def test_add_empty_chunks(vector_store: VectorStoreService) -> None:
    vector_store.add_chunks([], [])

    assert vector_store.count() == 0


def test_add_chunks_rejects_mismatched_embeddings(
    vector_store: VectorStoreService,
) -> None:
    chunks = create_chunks()

    with pytest.raises(ValueError, match="must match"):
        vector_store.add_chunks(
            chunks,
            [[0.1, 0.2, 0.3]],
        )


def test_add_chunks_rejects_empty_vectors(
    vector_store: VectorStoreService,
) -> None:
    chunks = create_chunks()

    with pytest.raises(ValueError, match="cannot be empty"):
        vector_store.add_chunks(
            chunks,
            [[], []],
        )


def test_add_chunks_rejects_inconsistent_dimensions(
    vector_store: VectorStoreService,
) -> None:
    chunks = create_chunks()

    with pytest.raises(ValueError, match="equal dimensions"):
        vector_store.add_chunks(
            chunks,
            [
                [0.1, 0.2],
                [0.3, 0.4, 0.5],
            ],
        )


def test_upsert_does_not_create_duplicates(
    vector_store: VectorStoreService,
) -> None:
    chunks = create_chunks()

    embeddings = [
        [0.1, 0.2, 0.3],
        [0.4, 0.5, 0.6],
    ]

    vector_store.add_chunks(chunks, embeddings)
    vector_store.add_chunks(chunks, embeddings)

    assert vector_store.count() == 2


def test_delete_document(vector_store: VectorStoreService) -> None:
    document_id = uuid4()
    chunks = create_chunks(document_id)

    vector_store.add_chunks(
        chunks,
        [
            [0.1, 0.2, 0.3],
            [0.4, 0.5, 0.6],
        ],
    )

    vector_store.delete_document(document_id)

    assert vector_store.count() == 0


def test_delete_document_preserves_other_documents(
    vector_store: VectorStoreService,
) -> None:
    first_document_id = uuid4()
    second_document_id = uuid4()

    first_chunks = create_chunks(first_document_id)
    second_chunks = create_chunks(second_document_id)

    vector_store.add_chunks(
        first_chunks + second_chunks,
        [
            [0.1, 0.2, 0.3],
            [0.4, 0.5, 0.6],
            [0.7, 0.8, 0.9],
            [0.2, 0.3, 0.4],
        ],
    )

    vector_store.delete_document(first_document_id)

    assert vector_store.count() == 2


def test_vector_store_persists_data(tmp_path) -> None:
    persist_dir = tmp_path / "persistent_chroma"

    first_store = VectorStoreService(
        persist_dir=persist_dir,
        collection_name="persistence_test",
    )

    chunks = create_chunks()

    first_store.add_chunks(
        chunks,
        [
            [0.1, 0.2, 0.3],
            [0.4, 0.5, 0.6],
        ],
    )

    second_store = VectorStoreService(
        persist_dir=persist_dir,
        collection_name="persistence_test",
    )

    assert second_store.count() == 2
