from unittest.mock import Mock
from uuid import uuid4

from app.schemas.retrieval import RetrievedChunk
from app.services.chat_service import (
    INSUFFICIENT_EVIDENCE_ANSWER,
    UNCITED_ANSWER_FALLBACK,
    ChatService,
)


def create_chunk(similarity: float = 0.8) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id="test-document:0",
        document_id=uuid4(),
        chunk_index=0,
        page_number=1,
        text="Retrieval-Augmented Generation combines retrieval and generation.",
        distance=1.0 - similarity,
        similarity=similarity,
    )


def create_service(
    chunks: list[RetrievedChunk],
) -> tuple[ChatService, Mock, Mock, Mock, Mock]:
    retrieval_service = Mock()
    retrieval_service.search.return_value = chunks

    generation_service = Mock()
    generation_service.generate.return_value = (
        "RAG combines retrieval with generation [S1]."
    )

    prompt_service = Mock()
    prompt_service.build_prompt.return_value = "Test prompt"

    document_repository = Mock()
    document_repository.get.return_value = Mock(
        filename="rag-guide.pdf",
    )

    service = ChatService(
        retrieval_service=retrieval_service,
        generation_service=generation_service,
        prompt_service=prompt_service,
        document_repository=document_repository,
        min_retrieval_similarity=0.25,
    )

    return (
        service,
        retrieval_service,
        generation_service,
        prompt_service,
        document_repository,
    )


def test_answer_returns_valid_citation() -> None:
    chunk = create_chunk()
    service, _, _, prompt_service, _ = create_service([chunk])

    response = service.answer("What is RAG?")

    assert response.answer == ("RAG combines retrieval with generation [S1].")
    assert response.retrieved_count == 1
    assert len(response.citations) == 1
    assert response.citations[0].source_id == "S1"
    assert response.citations[0].filename == "rag-guide.pdf"
    assert response.citations[0].page_number == 1

    prompt_service.build_prompt.assert_called_once()


def test_answer_skips_generation_when_no_chunks_are_relevant() -> None:
    chunk = create_chunk(similarity=0.1)
    service, _, generation_service, _, _ = create_service([chunk])

    response = service.answer("What is RAG?")

    assert response.answer == INSUFFICIENT_EVIDENCE_ANSWER
    assert response.citations == []
    assert response.retrieved_count == 0

    generation_service.generate.assert_not_called()


def test_answer_handles_empty_retrieval() -> None:
    service, _, generation_service, _, _ = create_service([])

    response = service.answer("What is RAG?")

    assert response.answer == INSUFFICIENT_EVIDENCE_ANSWER
    assert response.citations == []
    assert response.retrieved_count == 0

    generation_service.generate.assert_not_called()


def test_answer_rejects_uncited_generation() -> None:
    chunk = create_chunk()
    service, _, generation_service, _, _ = create_service([chunk])

    generation_service.generate.return_value = "RAG combines retrieval with generation."

    response = service.answer("What is RAG?")

    assert response.answer == UNCITED_ANSWER_FALLBACK
    assert response.citations == []


def test_answer_removes_unknown_citation_ids() -> None:
    chunk = create_chunk()
    service, _, generation_service, _, _ = create_service([chunk])

    generation_service.generate.return_value = (
        "RAG uses retrieved context [S1]. This extra claim has no valid source [S99]."
    )

    response = service.answer("What is RAG?")

    assert "[S1]" in response.answer
    assert "[S99]" not in response.answer
    assert len(response.citations) == 1


def test_answer_ignores_stale_document_vectors() -> None:
    chunk = create_chunk()
    service, _, generation_service, _, document_repository = create_service([chunk])

    document_repository.get.return_value = None

    response = service.answer("What is RAG?")

    assert response.answer == INSUFFICIENT_EVIDENCE_ANSWER
    assert response.citations == []
    generation_service.generate.assert_not_called()


def test_answer_passes_document_filter_to_retrieval() -> None:
    chunk = create_chunk()
    service, retrieval_service, _, _, _ = create_service([chunk])

    document_id = chunk.document_id

    service.answer(
        query="What is RAG?",
        top_k=3,
        document_id=document_id,
    )

    retrieval_service.search.assert_called_once_with(
        query="What is RAG?",
        top_k=3,
        document_id=document_id,
    )


# from uuid import uuid4
# from unittest.mock import MagicMock

# from app.schemas.retrieval import RetrievedChunk
# from app.services.chat_service import ChatService
# from app.services.prompt_service import PromptService


# def test_chat_returns_answer_with_valid_citation() -> None:
#     document_id = uuid4()

#     chunk = RetrievedChunk(
#         chunk_id=f"{document_id}:0",
#         document_id=document_id,
#         chunk_index=0,
#         page_number=1,
#         text="The document identifies three main findings.",
#         distance=0.1,
#         similarity=0.9,
#     )

#     retrieval_service = MagicMock()
#     retrieval_service.search.return_value = [chunk]

#     generation_service = MagicMock()
#     generation_service.generate.return_value = (
#         "The document identifies three main findings [S1]."
#     )

#     repository = MagicMock()
#     repository.get.return_value = MagicMock(filename="research.pdf")

#     service = ChatService(
#         retrieval_service=retrieval_service,
#         generation_service=generation_service,
#         prompt_service=PromptService(),
#         document_repository=repository,
#     )

#     response = service.answer(
#         query="What are the findings?",
#         top_k=5,
#     )

#     assert response.retrieved_count == 1
#     assert len(response.citations) == 1
#     assert response.citations[0].source_id == "S1"
#     assert response.citations[0].filename == "research.pdf"
#     assert response.citations[0].page_number == 1
#     assert "[S1]" in response.answer


# def test_chat_returns_message_when_no_chunks_found() -> None:
#     retrieval_service = MagicMock()
#     retrieval_service.search.return_value = []

#     generation_service = MagicMock()
#     repository = MagicMock()

#     service = ChatService(
#         retrieval_service=retrieval_service,
#         generation_service=generation_service,
#         prompt_service=PromptService(),
#         document_repository=repository,
#     )

#     response = service.answer(
#         query="What are the findings?",
#     )

#     assert response.retrieved_count == 0
#     assert response.citations == []
#     assert "couldn't find relevant information" in response.answer
#     generation_service.generate.assert_not_called()


# def test_chat_removes_unknown_citation_ids() -> None:
#     document_id = uuid4()

#     chunk = RetrievedChunk(
#         chunk_id=f"{document_id}:0",
#         document_id=document_id,
#         chunk_index=0,
#         page_number=2,
#         text="The report describes the project results.",
#         distance=0.2,
#         similarity=0.8,
#     )

#     retrieval_service = MagicMock()
#     retrieval_service.search.return_value = [chunk]

#     generation_service = MagicMock()
#     generation_service.generate.return_value = (
#         "The report describes the results [S1]. "
#         "Another claim has no valid source [S99]."
#     )

#     repository = MagicMock()
#     repository.get.return_value = MagicMock(filename="report.pdf")

#     service = ChatService(
#         retrieval_service=retrieval_service,
#         generation_service=generation_service,
#         prompt_service=PromptService(),
#         document_repository=repository,
#     )

#     response = service.answer("Summarize the report.")

#     assert len(response.citations) == 1
#     assert response.citations[0].source_id == "S1"
#     assert "[S99]" not in response.answer
