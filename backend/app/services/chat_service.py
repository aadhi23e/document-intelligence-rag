import logging
import re
from uuid import UUID

from app.schemas.chat import ChatCitation, ChatResponse
from app.schemas.retrieval import RetrievedChunk
from app.services.generation_service import GeminiGenerationService
from app.services.prompt_service import PromptService
from app.services.retrieval_service import RetrievalService
from app.repositories.document_repository import DocumentRepository

logger = logging.getLogger(__name__)

SOURCE_PATTERN = re.compile(r"\[(S\d+)\]")


class ChatService:
    def __init__(
        self,
        retrieval_service: RetrievalService,
        generation_service: GeminiGenerationService,
        prompt_service: PromptService,
        document_repository: DocumentRepository,
    ) -> None:
        self.retrieval_service = retrieval_service
        self.generation_service = generation_service
        self.prompt_service = prompt_service
        self.document_repository = document_repository

    def answer(
        self,
        query: str,
        top_k: int = 5,
        document_id: UUID | None = None,
    ) -> ChatResponse:
        logger.info("rag_request_started top_k=%d", top_k)

        retrieved_chunks = self.retrieval_service.search(
            query=query,
            top_k=top_k,
            document_id=document_id,
        )

        logger.info(
            "rag_retrieval_completed result_count=%d",
            len(retrieved_chunks),
        )

        if not retrieved_chunks:
            return ChatResponse(
                query=query,
                answer=(
                    "I couldn't find relevant information in the "
                    "available documents to answer that question."
                ),
                citations=[],
                retrieved_count=0,
            )

        sources: list[tuple[str, RetrievedChunk]] = []
        citation_lookup: dict[str, ChatCitation] = {}
        document_cache: dict[UUID, str | None] = {}

        for index, chunk in enumerate(retrieved_chunks, start=1):
            source_id = f"S{index}"

            if chunk.document_id not in document_cache:
                document = self.document_repository.get(chunk.document_id)
                document_cache[chunk.document_id] = (
                    document.filename if document else None
                )

            filename = document_cache[chunk.document_id]

            # Ignore stale vectors whose document metadata no longer exists.
            if filename is None:
                logger.warning(
                    "rag_source_metadata_missing document_id=%s",
                    chunk.document_id,
                )
                continue

            sources.append((source_id, chunk))

            citation_lookup[source_id] = ChatCitation(
                source_id=source_id,
                document_id=chunk.document_id,
                filename=filename,
                page_number=chunk.page_number,
                chunk_id=chunk.chunk_id,
                similarity=chunk.similarity,
            )

        if not sources:
            return ChatResponse(
                query=query,
                answer=(
                    "I couldn't find valid document sources for this "
                    "question. Please try uploading the document again."
                ),
                citations=[],
                retrieved_count=0,
            )

        prompt = self.prompt_service.build_prompt(
            query=query,
            sources=sources,
        )

        answer = self.generation_service.generate(prompt)

        # Keep only citation identifiers that actually belong to
        # retrieved sources.
        cited_ids = list(dict.fromkeys(SOURCE_PATTERN.findall(answer)))
        valid_ids = [
            source_id for source_id in cited_ids if source_id in citation_lookup
        ]

        # Remove fabricated citation markers from the displayed answer.
        answer = SOURCE_PATTERN.sub(
            lambda match: match.group(0) if match.group(1) in citation_lookup else "",
            answer,
        ).strip()

        citations = [citation_lookup[source_id] for source_id in valid_ids]

        logger.info(
            "rag_request_completed retrieved_count=%d citation_count=%d",
            len(retrieved_chunks),
            len(citations),
        )

        return ChatResponse(
            query=query,
            answer=answer,
            citations=citations,
            retrieved_count=len(retrieved_chunks),
        )
