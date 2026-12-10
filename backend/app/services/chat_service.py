
import logging
import re
from time import perf_counter
from uuid import UUID

from app.repositories.document_repository import DocumentRepository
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
from app.schemas.document import DocumentResponse
from app.services.generation_service import GeminiGenerationService
from app.services.prompt_service import (
    PROMPT_VERSION,
    PromptService,
    PromptSource,
)
from app.services.retrieval_service import RetrievalService

logger = logging.getLogger(__name__)

SOURCE_PATTERN = re.compile(r"\[(S\d+(?:\s*,\s*S\d+)*)\]")

INSUFFICIENT_EVIDENCE_ANSWER = (
    "I couldn't find enough relevant information in the uploaded "
    "documents to answer this question reliably."
)

UNCITED_ANSWER_FALLBACK = (
    "I found relevant information in the uploaded documents, but "
    "I couldn't reliably connect the generated answer to a specific "
    "source. Please try rephrasing your question."
)


class ChatService:
    """Coordinate retrieval, prompt construction, and answer generation."""

    def __init__(
        self,
        retrieval_service: RetrievalService,
        document_repository: DocumentRepository,
        generation_service: GeminiGenerationService,
        prompt_service: PromptService,
        min_retrieval_similarity: float,
        embedding_model_name: str,
    ) -> None:
        self.retrieval_service = retrieval_service
        self.repository = document_repository
        self.generation_service = generation_service
        self.prompt_service = prompt_service
        self.min_retrieval_similarity = min_retrieval_similarity
        self.embedding_model_name = embedding_model_name

    @staticmethod
    def _extract_cited_source_ids(answer: str) -> set[str]:
        """Extract source IDs referenced by the generated answer."""

        source_ids: set[str] = set()

        for match in SOURCE_PATTERN.finditer(answer):
            identifiers = match.group(1).split(",")

            source_ids.update(
                identifier.strip()
                for identifier in identifiers
            )

        return source_ids

    @staticmethod
    def _clean_invalid_citations(
        answer: str,
        valid_source_ids: set[str],
    ) -> str:
        """Remove citation markers that reference unknown sources."""

        def replace_marker(match: re.Match[str]) -> str:
            identifiers = match.group(1).split(",")

            valid_identifiers = [
                identifier.strip()
                for identifier in identifiers
                if identifier.strip() in valid_source_ids
            ]

            if not valid_identifiers:
                return ""

            return "[" + ", ".join(valid_identifiers) + "]"

        return SOURCE_PATTERN.sub(replace_marker, answer).strip()

    @staticmethod
    def _make_excerpt(text: str, max_length: int = 400) -> str:
        """Create a short preview of a retrieved chunk."""

        normalized = " ".join(text.split())

        if len(normalized) <= max_length:
            return normalized

        return normalized[:max_length].rstrip() + "..."

    def answer(
        self,
        query: str,
        top_k: int = 5,
        document_id: UUID | None = None,
        request_id: str | None = None,
    ) -> ChatResponse:
        """Generate a grounded answer with source traceability."""

        total_start = perf_counter()

        logger.info(
            "chat_request_started request_id=%s document_id=%s top_k=%s",
            request_id,
            document_id,
            top_k,
        )

        # Stage 1: Retrieve document chunks.
        retrieval_start = perf_counter()

        retrieved_chunks = self.retrieval_service.search(
            query=query,
            top_k=top_k,
            document_id=document_id,
        )

        retrieval_duration_ms = (
            perf_counter() - retrieval_start
        ) * 1000

        retrieved_count = len(retrieved_chunks)

        logger.info(
            "chat_retrieval_completed request_id=%s "
            "retrieved_count=%s duration_ms=%.2f",
            request_id,
            retrieved_count,
            retrieval_duration_ms,
        )

        # Stage 2: Resolve document information and assign source IDs.
        document_cache: dict[UUID, DocumentResponse | None] = {}
        sources: list[ChatSource] = []

        for index, chunk in enumerate(retrieved_chunks, start=1):
            if chunk.document_id not in document_cache:
                document_cache[chunk.document_id] = (
                    self.repository.get(chunk.document_id)
                )

            document = document_cache[chunk.document_id]

            if document is None:
                logger.warning(
                    "chat_source_document_missing request_id=%s "
                    "document_id=%s chunk_id=%s",
                    request_id,
                    chunk.document_id,
                    chunk.chunk_id,
                )
                continue

            source_id = f"S{index}"

            sources.append(
                ChatSource(
                    source_id=source_id,
                    document_id=chunk.document_id,
                    filename=document.filename,
                    page_number=chunk.page_number,
                    chunk_id=chunk.chunk_id,
                    similarity=chunk.similarity,
                    excerpt=self._make_excerpt(chunk.text),
                    used_in_context=False,
                    cited_in_answer=False,
                )
            )

        # Stage 3: Filter chunks using the configured threshold.
        relevant_sources = [
            source
            for source in sources
            if source.similarity >= self.min_retrieval_similarity
        ]

        relevant_count = len(relevant_sources)

        # Build the chunk lookup once instead of scanning repeatedly.
        chunks_by_id = {
            chunk.chunk_id: chunk
            for chunk in retrieved_chunks
        }

        context_sources = [
            PromptSource(
                source_id=source.source_id,
                filename=source.filename,
                page_number=source.page_number,
                text=chunks_by_id[source.chunk_id].text,
            )
            for source in relevant_sources
            if source.chunk_id in chunks_by_id
        ]

        context_source_ids = {
            source.source_id
            for source in context_sources
        }

        sources = [
            source.model_copy(
                update={
                    "used_in_context": (
                        source.source_id in context_source_ids
                    )
                }
            )
            for source in sources
        ]

        context_count = len(context_sources)

        logger.info(
            "chat_context_prepared request_id=%s "
            "relevant_count=%s context_count=%s",
            request_id,
            relevant_count,
            context_count,
        )

        # Stage 4: Handle insufficient evidence without calling Gemini.
        if not context_sources:
            total_duration_ms = (
                perf_counter() - total_start
            ) * 1000

            logger.info(
                "chat_generation_skipped request_id=%s "
                "reason=insufficient_evidence",
                request_id,
            )

            return ChatResponse(
                request_id=request_id,
                query=query,
                answer=INSUFFICIENT_EVIDENCE_ANSWER,
                citations=[],
                sources=sources,
                retrieved_count=retrieved_count,
                metadata=ChatMetadata(
                    retrieval=RetrievalMetadata(
                        requested_top_k=top_k,
                        retrieved_count=retrieved_count,
                        relevant_count=relevant_count,
                        context_count=context_count,
                        cited_count=0,
                        similarity_threshold=self.min_retrieval_similarity,
                        embedding_model=self.embedding_model_name,
                    ),
                    generation=GenerationMetadata(
                        provider="google",
                        model=self.generation_service.model_name,
                        status="skipped_insufficient_evidence",
                        prompt_version=PROMPT_VERSION,
                        token_usage=TokenUsage(),
                    ),
                    performance=PerformanceMetadata(
                        retrieval_duration_ms=retrieval_duration_ms,
                        generation_duration_ms=None,
                        total_duration_ms=total_duration_ms,
                    ),
                    grounding=GroundingMetadata(
                        has_relevant_context=False,
                        has_citations=False,
                        insufficient_evidence=True,
                    ),
                ),
            )

        # Stage 5: Build the grounded prompt.
        prompt = self.prompt_service.build_prompt(
            query=query,
            sources=context_sources,
        )

        # Stage 6: Generate the answer.
        generation_start = perf_counter()

        generation_result = self.generation_service.generate(prompt)

        generation_duration_ms = (
            perf_counter() - generation_start
        ) * 1000

        # Stage 7: Validate generated citation identifiers.
        valid_source_ids = context_source_ids

        cited_source_ids = (
            self._extract_cited_source_ids(
                generation_result.answer
            )
            & valid_source_ids
        )

        cleaned_answer = self._clean_invalid_citations(
            generation_result.answer,
            valid_source_ids,
        )

        if not cited_source_ids:
            logger.warning(
                "chat_answer_without_valid_citations request_id=%s",
                request_id,
            )
            cleaned_answer = UNCITED_ANSWER_FALLBACK

        # Stage 8: Build citation objects.
        citations = [
            ChatCitation(
                source_id=source.source_id,
                document_id=source.document_id,
                filename=source.filename,
                page_number=source.page_number,
                chunk_id=source.chunk_id,
                similarity=source.similarity,
                excerpt=source.excerpt,
            )
            for source in relevant_sources
            if source.source_id in cited_source_ids
        ]

        # Update source citation tracking.
        sources = [
            source.model_copy(
                update={
                    "cited_in_answer": (
                        source.source_id in cited_source_ids
                    )
                }
            )
            for source in sources
        ]

        total_duration_ms = (
            perf_counter() - total_start
        ) * 1000

        logger.info(
            "chat_request_completed request_id=%s "
            "retrieved_count=%s relevant_count=%s "
            "context_count=%s cited_count=%s duration_ms=%.2f",
            request_id,
            retrieved_count,
            relevant_count,
            context_count,
            len(citations),
            total_duration_ms,
        )

        return ChatResponse(
            request_id=request_id,
            query=query,
            answer=cleaned_answer,
            citations=citations,
            sources=sources,
            retrieved_count=retrieved_count,
            metadata=ChatMetadata(
                retrieval=RetrievalMetadata(
                    requested_top_k=top_k,
                    retrieved_count=retrieved_count,
                    relevant_count=relevant_count,
                    context_count=context_count,
                    cited_count=len(citations),
                    similarity_threshold=self.min_retrieval_similarity,
                    embedding_model=self.embedding_model_name,
                ),
                generation=GenerationMetadata(
                    provider=generation_result.provider,
                    model=generation_result.model,
                    status="completed",
                    prompt_version=PROMPT_VERSION,
                    finish_reason=generation_result.finish_reason,
                    token_usage=TokenUsage(
                        input_tokens=generation_result.input_tokens,
                        output_tokens=generation_result.output_tokens,
                        total_tokens=generation_result.total_tokens,
                    ),
                ),
                performance=PerformanceMetadata(
                    retrieval_duration_ms=retrieval_duration_ms,
                    generation_duration_ms=generation_duration_ms,
                    total_duration_ms=total_duration_ms,
                ),
                grounding=GroundingMetadata(
                    has_relevant_context=True,
                    has_citations=bool(citations),
                    insufficient_evidence=False,
                ),
            ),
        )
