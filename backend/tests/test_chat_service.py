from uuid import uuid4
from unittest.mock import MagicMock

from app.schemas.retrieval import RetrievedChunk
from app.services.chat_service import ChatService
from app.services.prompt_service import PromptService


def test_chat_returns_answer_with_valid_citation() -> None:
    document_id = uuid4()

    chunk = RetrievedChunk(
        chunk_id=f"{document_id}:0",
        document_id=document_id,
        chunk_index=0,
        page_number=1,
        text="The document identifies three main findings.",
        distance=0.1,
        similarity=0.9,
    )

    retrieval_service = MagicMock()
    retrieval_service.search.return_value = [chunk]

    generation_service = MagicMock()
    generation_service.generate.return_value = (
        "The document identifies three main findings [S1]."
    )

    repository = MagicMock()
    repository.get.return_value = MagicMock(filename="research.pdf")

    service = ChatService(
        retrieval_service=retrieval_service,
        generation_service=generation_service,
        prompt_service=PromptService(),
        document_repository=repository,
    )

    response = service.answer(
        query="What are the findings?",
        top_k=5,
    )

    assert response.retrieved_count == 1
    assert len(response.citations) == 1
    assert response.citations[0].source_id == "S1"
    assert response.citations[0].filename == "research.pdf"
    assert response.citations[0].page_number == 1
    assert "[S1]" in response.answer


def test_chat_returns_message_when_no_chunks_found() -> None:
    retrieval_service = MagicMock()
    retrieval_service.search.return_value = []

    generation_service = MagicMock()
    repository = MagicMock()

    service = ChatService(
        retrieval_service=retrieval_service,
        generation_service=generation_service,
        prompt_service=PromptService(),
        document_repository=repository,
    )

    response = service.answer(
        query="What are the findings?",
    )

    assert response.retrieved_count == 0
    assert response.citations == []
    assert "couldn't find relevant information" in response.answer
    generation_service.generate.assert_not_called()


def test_chat_removes_unknown_citation_ids() -> None:
    document_id = uuid4()

    chunk = RetrievedChunk(
        chunk_id=f"{document_id}:0",
        document_id=document_id,
        chunk_index=0,
        page_number=2,
        text="The report describes the project results.",
        distance=0.2,
        similarity=0.8,
    )

    retrieval_service = MagicMock()
    retrieval_service.search.return_value = [chunk]

    generation_service = MagicMock()
    generation_service.generate.return_value = (
        "The report describes the results [S1]. "
        "Another claim has no valid source [S99]."
    )

    repository = MagicMock()
    repository.get.return_value = MagicMock(filename="report.pdf")

    service = ChatService(
        retrieval_service=retrieval_service,
        generation_service=generation_service,
        prompt_service=PromptService(),
        document_repository=repository,
    )

    response = service.answer("Summarize the report.")

    assert len(response.citations) == 1
    assert response.citations[0].source_id == "S1"
    assert "[S99]" not in response.answer
