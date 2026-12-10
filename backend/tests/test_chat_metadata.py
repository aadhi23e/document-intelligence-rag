from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

from app.services.chat_service import (
    INSUFFICIENT_EVIDENCE_ANSWER,
    ChatService,
)
from app.services.generation_service import GenerationResult
from app.services.prompt_service import PromptService


def create_chunk(
    *,
    chunk_id: str = "chunk-1",
    similarity: float = 0.42,
) -> SimpleNamespace:
    return SimpleNamespace(
        chunk_id=chunk_id,
        document_id=uuid4(),
        page_number=10,
        text="A pure function has no side effects.",
        similarity=similarity,
    )


def create_service(
    chunks: list[SimpleNamespace],
    answer: str = "A pure function has no side effects [S1].",
) -> tuple[ChatService, Mock, Mock]:
    retrieval_service = Mock()
    retrieval_service.search.return_value = chunks

    repository = Mock()
    repository.get.side_effect = lambda document_id: SimpleNamespace(
        filename="programming.pdf",
    )

    generation_service = Mock()
    generation_service.model_name = "gemini-test-model"
    generation_service.generate.return_value = GenerationResult(
        answer=answer,
        provider="google",
        model="gemini-test-model",
        input_tokens=500,
        output_tokens=100,
        total_tokens=600,
        finish_reason="STOP",
    )

    service = ChatService(
        retrieval_service=retrieval_service,
        document_repository=repository,
        generation_service=generation_service,
        prompt_service=PromptService(),
        min_retrieval_similarity=0.25,
        embedding_model_name="test-embedding-model",
    )

    return service, retrieval_service, generation_service


def test_chat_response_contains_source_traceability() -> None:
    service, _, _ = create_service([create_chunk()])

    response = service.answer(
        query="What is a pure function?",
        request_id="request-123",
    )

    assert response.request_id == "request-123"
    assert response.retrieved_count == 1

    assert len(response.sources) == 1
    assert response.sources[0].source_id == "S1"
    assert response.sources[0].used_in_context is True
    assert response.sources[0].cited_in_answer is True

    assert len(response.citations) == 1
    assert response.citations[0].page_number == 10

    assert response.metadata.retrieval.retrieved_count == 1
    assert response.metadata.retrieval.relevant_count == 1
    assert response.metadata.retrieval.context_count == 1
    assert response.metadata.retrieval.cited_count == 1


def test_chat_response_contains_generation_metadata() -> None:
    service, _, _ = create_service([create_chunk()])

    response = service.answer("What is a pure function?")

    generation = response.metadata.generation

    assert generation.provider == "google"
    assert generation.model == "gemini-test-model"
    assert generation.status == "completed"
    assert generation.prompt_version == "v2"

    assert generation.token_usage.input_tokens == 500
    assert generation.token_usage.output_tokens == 100
    assert generation.token_usage.total_tokens == 600


def test_chat_does_not_generate_without_relevant_context() -> None:
    service, _, generation_service = create_service(
        [create_chunk(similarity=0.10)],
    )

    response = service.answer("What is a pure function?")

    assert response.answer == INSUFFICIENT_EVIDENCE_ANSWER
    assert response.citations == []

    assert response.sources[0].used_in_context is False
    assert response.sources[0].cited_in_answer is False

    assert response.metadata.generation.status == "skipped_insufficient_evidence"
    assert response.metadata.grounding.insufficient_evidence is True

    generation_service.generate.assert_not_called()


def test_unknown_citation_is_not_returned() -> None:
    service, _, _ = create_service(
        [create_chunk()],
        answer="A pure function has no side effects [S99].",
    )

    response = service.answer("What is a pure function?")

    assert response.citations == []
    assert "[S99]" not in response.answer
    assert response.metadata.grounding.has_citations is False


def test_uncited_sources_are_not_marked_as_cited() -> None:
    service, _, _ = create_service(
        [create_chunk()],
        answer="A pure function has no side effects.",
    )

    response = service.answer("What is a pure function?")

    assert response.citations == []
    assert response.sources[0].used_in_context is True
    assert response.sources[0].cited_in_answer is False
