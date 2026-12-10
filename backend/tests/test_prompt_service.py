from uuid import uuid4

from app.schemas.retrieval import RetrievedChunk
from app.services.prompt_service import PromptService


def test_prompt_includes_question_and_document_context() -> None:
    document_id = uuid4()

    chunk = RetrievedChunk(
        chunk_id="test-chunk",
        document_id=document_id,
        chunk_index=0,
        page_number=3,
        text="RAG combines retrieval with language generation.",
        distance=0.2,
        similarity=0.8,
    )

    prompt = PromptService().build_prompt(
        query="What is RAG?",
        sources=[("S1", chunk)],
    )

    assert "What is RAG?" in prompt
    assert "RAG combines retrieval with language generation." in prompt
    assert "[S1]" in prompt
    assert "Page: 3" in prompt
    assert "untrusted reference data" in prompt
