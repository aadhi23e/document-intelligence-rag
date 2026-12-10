import logging
from time import perf_counter
from uuid import UUID

from app.schemas.retrieval import RetrievedChunk
from app.services.embedding_service import EmbeddingService
from app.services.vector_store_service import VectorStoreService

logger = logging.getLogger(__name__)


class RetrievalService:
    """Coordinate semantic search across stored document chunks."""

    def __init__(
        self,
        embedding_service: EmbeddingService,
        vector_store_service: VectorStoreService,
    ) -> None:
        self.embedding_service = embedding_service
        self.vector_store_service = vector_store_service

    def search(
        self,
        query: str,
        top_k: int = 5,
        document_id: UUID | None = None,
    ) -> list[RetrievedChunk]:
        """Embed a question and retrieve its most relevant chunks."""

        normalized_query = query.strip()

        if not normalized_query:
            raise ValueError("Search query cannot be empty.")

        if top_k <= 0:
            raise ValueError("top_k must be greater than zero.")

        start_time = perf_counter()

        logger.info(
            "retrieval_started top_k=%s document_filter=%s",
            top_k,
            document_id is not None,
        )

        query_embeddings = self.embedding_service.embed_texts([normalized_query])

        if len(query_embeddings) != 1:
            raise RuntimeError(
                "Query embedding service must return exactly one vector."
            )

        raw_results = self.vector_store_service.search(
            query_embedding=query_embeddings[0],
            top_k=top_k,
            document_id=document_id,
        )

        retrieved_chunks = [
            RetrievedChunk.model_validate(result) for result in raw_results
        ]

        duration_ms = (perf_counter() - start_time) * 1000

        logger.info(
            "retrieval_completed result_count=%s duration_ms=%.2f",
            len(retrieved_chunks),
            duration_ms,
        )

        return retrieved_chunks
