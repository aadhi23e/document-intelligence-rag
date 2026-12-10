from unittest.mock import Mock
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.routes import chat
from app.schemas.chat import (
    ChatCitation,
    ChatMetadata,
    ChatResponse,
    ChatSource,
    GenerationMetadata,
    GroundingMetadata,
    PerformanceMetadata,
    RetrievalMetadata,
    TokenUsage,
)
from app.services.generation_service import (
    GenerationError,
    GenerationNotConfiguredError,
)


def create_test_client() -> tuple[TestClient, Mock]:
    application = FastAPI()
    chat_service = Mock()

    application.state.chat_service = chat_service
    application.include_router(chat.router, prefix="/api/v1")

    return TestClient(application), chat_service


def create_chat_response() -> ChatResponse:
    document_id = uuid4()

    return ChatResponse(
        request_id="test-request",
        query="What is RAG?",
        answer="RAG combines retrieval and generation [S1].",
        citations=[
            ChatCitation(
                source_id="S1",
                document_id=document_id,
                filename="rag-guide.pdf",
                page_number=1,
                chunk_id=f"{document_id}:0",
                similarity=0.8,
                excerpt="RAG combines retrieval with generation.",
            ),
        ],
        sources=[
            ChatSource(
                source_id="S1",
                document_id=document_id,
                filename="rag-guide.pdf",
                page_number=1,
                chunk_id=f"{document_id}:0",
                similarity=0.8,
                excerpt="RAG combines retrieval with generation.",
                used_in_context=True,
                cited_in_answer=True,
            ),
        ],
        retrieved_count=1,
        metadata=ChatMetadata(
            retrieval=RetrievalMetadata(
                requested_top_k=5,
                retrieved_count=1,
                relevant_count=1,
                context_count=1,
                cited_count=1,
                similarity_threshold=0.25,
                embedding_model="test-embedding-model",
            ),
            generation=GenerationMetadata(
                provider="google",
                model="test-model",
                status="completed",
                prompt_version="v2",
                token_usage=TokenUsage(
                    input_tokens=100,
                    output_tokens=50,
                    total_tokens=150,
                ),
            ),
            performance=PerformanceMetadata(
                retrieval_duration_ms=10.0,
                generation_duration_ms=20.0,
                total_duration_ms=30.0,
            ),
            grounding=GroundingMetadata(
                has_relevant_context=True,
                has_citations=True,
                insufficient_evidence=False,
            ),
        ),
    )


def test_chat_endpoint_returns_answer_and_citations() -> None:
    client, chat_service = create_test_client()
    chat_service.answer.return_value = create_chat_response()

    response = client.post(
        "/api/v1/chat",
        json={"query": "What is RAG?"},
    )

    assert response.status_code == 200

    body = response.json()

    assert body["query"] == "What is RAG?"
    assert body["retrieved_count"] == 1
    assert body["citations"][0]["filename"] == "rag-guide.pdf"
    assert body["citations"][0]["excerpt"]

    chat_service.answer.assert_called_once()


def test_chat_endpoint_validates_empty_query() -> None:
    client, _ = create_test_client()

    response = client.post(
        "/api/v1/chat",
        json={"query": "   "},
    )

    assert response.status_code == 422


def test_chat_endpoint_handles_missing_api_key() -> None:
    client, chat_service = create_test_client()
    chat_service.answer.side_effect = GenerationNotConfiguredError()

    response = client.post(
        "/api/v1/chat",
        json={"query": "What is RAG?"},
    )

    assert response.status_code == 503
    assert response.json()["detail"] == ("Answer generation is not configured.")


def test_chat_endpoint_handles_generation_failure() -> None:
    client, chat_service = create_test_client()
    chat_service.answer.side_effect = GenerationError()

    response = client.post(
        "/api/v1/chat",
        json={"query": "What is RAG?"},
    )

    assert response.status_code == 502
    assert response.json()["detail"] == ("The answer generation provider failed.")
