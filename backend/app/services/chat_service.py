import logging
import re
from uuid import UUID

from app.repositories.document_repository import DocumentRepository
from app.schemas.chat import ChatCitation, ChatResponse
from app.schemas.retrieval import RetrievedChunk
from app.services.generation_service import GeminiGenerationService
from app.services.prompt_service import PromptService
from app.services.retrieval_service import RetrievalService

logger = logging.getLogger(__name__)

SOURCE_PATTERN = re.compile(r"\[(S\d+)\]")

INSUFFICIENT_EVIDENCE_ANSWER = (
    "I couldn't find enough relevant information in the available "
    "documents to answer that question reliably."
)

UNCITED_ANSWER_FALLBACK = (
    "I couldn't produce an answer with valid document citations. "
    "Please try rephrasing your question."
)


class ChatService:
    def __init__(
        self,
        retrieval_service: RetrievalService,
        generation_service: GeminiGenerationService,
        prompt_service: PromptService,
        document_repository: DocumentRepository,
        min_retrieval_similarity: float = 0.25,
    ) -> None:
        self.retrieval_service = retrieval_service
        self.generation_service = generation_service
        self.prompt_service = prompt_service
        self.document_repository = document_repository
        self.min_retrieval_similarity = min_retrieval_similarity

    def answer(
        self,
        query: str,
        top_k: int = 5,
        document_id: UUID | None = None,
    ) -> ChatResponse:
        logger.info(
            "rag_request_started top_k=%d document_filter=%s",
            top_k,
            document_id is not None,
        )

        retrieved_chunks = self.retrieval_service.search(
            query=query,
            top_k=top_k,
            document_id=document_id,
        )

        relevant_chunks = [
            chunk
            for chunk in retrieved_chunks
            if chunk.similarity >= self.min_retrieval_similarity
        ]

        logger.info(
            "rag_retrieval_completed retrieved_count=%d relevant_count=%d",
            len(retrieved_chunks),
            len(relevant_chunks),
        )

        if not relevant_chunks:
            logger.info("rag_answer_skipped reason=insufficient_evidence")

            return ChatResponse(
                query=query,
                answer=INSUFFICIENT_EVIDENCE_ANSWER,
                citations=[],
                retrieved_count=0,
            )

        sources: list[tuple[str, RetrievedChunk]] = []
        citation_lookup: dict[str, ChatCitation] = {}
        document_cache: dict[UUID, str | None] = {}

        for index, chunk in enumerate(relevant_chunks, start=1):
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
            logger.warning("rag_answer_skipped reason=no_valid_document_sources")

            return ChatResponse(
                query=query,
                answer=INSUFFICIENT_EVIDENCE_ANSWER,
                citations=[],
                retrieved_count=0,
            )

        prompt = self.prompt_service.build_prompt(
            query=query,
            sources=sources,
        )

        answer = self.generation_service.generate(prompt)

        # Extract unique citation IDs in the order they appear.
        cited_ids = list(dict.fromkeys(SOURCE_PATTERN.findall(answer)))

        # Only citations belonging to retrieved sources are valid.
        valid_ids = [
            source_id for source_id in cited_ids if source_id in citation_lookup
        ]

        # Remove invalid citation markers.
        answer = SOURCE_PATTERN.sub(
            lambda match: match.group(0) if match.group(1) in citation_lookup else "",
            answer,
        ).strip()

        # Do not return a generated answer that has no valid citations.
        if not valid_ids:
            logger.warning(
                "rag_answer_rejected reason=no_valid_citations",
            )

            return ChatResponse(
                query=query,
                answer=UNCITED_ANSWER_FALLBACK,
                citations=[],
                retrieved_count=len(relevant_chunks),
            )

        citations = [citation_lookup[source_id] for source_id in valid_ids]

        logger.info(
            "rag_request_completed retrieved_count=%d citation_count=%d",
            len(relevant_chunks),
            len(citations),
        )

        return ChatResponse(
            query=query,
            answer=answer,
            citations=citations,
            retrieved_count=len(relevant_chunks),
        )
