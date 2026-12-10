from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.services.retrieval_service import RetrievalService


@pytest.fixture
def retrieval_dependencies() -> tuple[
    RetrievalService,
    MagicMock,
    MagicMock,
]:
    embedding_service = MagicMock()
    vector_store_service = MagicMock()

    embedding_service.embed_texts.return_value = [
        [0.1, 0.2, 0.3],
    ]

    vector_store_service.search.return_value = [
        {
            "chunk_id": "document-1:0",
            "document_id": str(uuid4()),
            "chunk_index": 0,
            "page_number": 1,
            "text": "The document describes artificial intelligence.",
            "distance": 0.12,
            "similarity": 0.88,
        },
    ]

    service = RetrievalService(
        embedding_service=embedding_service,
        vector_store_service=vector_store_service,
    )

    return service, embedding_service, vector_store_service


def test_search_returns_relevant_chunks(
    retrieval_dependencies: tuple[
        RetrievalService,
        MagicMock,
        MagicMock,
    ],
) -> None:
    service, embedding_service, vector_store_service = retrieval_dependencies

    results = service.search(
        query="What is artificial intelligence?",
        top_k=5,
    )

    assert len(results) == 1
    assert results[0].page_number == 1
    assert results[0].similarity == 0.88

    embedding_service.embed_texts.assert_called_once_with(
        ["What is artificial intelligence?"]
    )
    vector_store_service.search.assert_called_once()


def test_search_passes_document_filter(
    retrieval_dependencies: tuple[
        RetrievalService,
        MagicMock,
        MagicMock,
    ],
) -> None:
    service, _, vector_store_service = retrieval_dependencies
    document_id = uuid4()

    service.search(
        query="Find the conclusion.",
        document_id=document_id,
    )

    vector_store_service.search.assert_called_once_with(
        query_embedding=[0.1, 0.2, 0.3],
        top_k=5,
        document_id=document_id,
    )


def test_search_rejects_empty_query(
    retrieval_dependencies: tuple[
        RetrievalService,
        MagicMock,
        MagicMock,
    ],
) -> None:
    service, embedding_service, vector_store_service = retrieval_dependencies

    with pytest.raises(ValueError, match="empty"):
        service.search("   ")

    embedding_service.embed_texts.assert_not_called()
    vector_store_service.search.assert_not_called()


def test_search_rejects_invalid_top_k(
    retrieval_dependencies: tuple[
        RetrievalService,
        MagicMock,
        MagicMock,
    ],
) -> None:
    service, embedding_service, vector_store_service = retrieval_dependencies

    with pytest.raises(ValueError, match="top_k"):
        service.search("Find something", top_k=0)

    embedding_service.embed_texts.assert_not_called()
    vector_store_service.search.assert_not_called()


def test_search_handles_no_results(
    retrieval_dependencies: tuple[
        RetrievalService,
        MagicMock,
        MagicMock,
    ],
) -> None:
    service, _, vector_store_service = retrieval_dependencies
    vector_store_service.search.return_value = []

    results = service.search("A question with no matches")

    assert results == []


def test_search_rejects_invalid_embedding_count(
    retrieval_dependencies: tuple[
        RetrievalService,
        MagicMock,
        MagicMock,
    ],
) -> None:
    service, embedding_service, vector_store_service = retrieval_dependencies
    embedding_service.embed_texts.return_value = []

    with pytest.raises(RuntimeError, match="exactly one"):
        service.search("Find something")

    vector_store_service.search.assert_not_called()
