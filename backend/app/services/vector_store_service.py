import logging
from pathlib import Path
from uuid import UUID
from collections.abc import Mapping

import chromadb
import numpy as np
from chromadb.api.types import Where

from app.schemas.chunk import DocumentChunk

logger = logging.getLogger(__name__)


class VectorStoreService:
    """Manage document embeddings using persistent ChromaDB storage."""

    def __init__(
        self,
        persist_dir: Path,
        collection_name: str,
    ) -> None:
        self.persist_dir = persist_dir
        self.collection_name = collection_name

        self.persist_dir.mkdir(parents=True, exist_ok=True)

        logger.info(
            "vector_store_initializing path=%s collection=%s",
            self.persist_dir,
            self.collection_name,
        )

        self.client = chromadb.PersistentClient(
            path=str(self.persist_dir),
        )

        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

        logger.info(
            "vector_store_initialized collection=%s existing_vectors=%s",
            self.collection_name,
            self.collection.count(),
        )

    @staticmethod
    def _document_filter(document_id: UUID) -> Where:
        """Build a ChromaDB metadata filter for a document."""
        return {"document_id": str(document_id)}

    @staticmethod
    def _metadata_int(metadata: Mapping[str, object], key: str) -> int:
        """Read and validate an integer metadata value."""
        value = metadata.get(key)

        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"Invalid integer metadata value for '{key}'.")

        return int(value)

    @staticmethod
    def _metadata_string(metadata: Mapping[str, object], key: str) -> str:
        """Read and validate a string metadata value."""
        value = metadata.get(key)

        if not isinstance(value, str):
            raise ValueError(f"Invalid string metadata value for '{key}'.")

        return value

    def add_chunks(
        self,
        chunks: list[DocumentChunk],
        embeddings: list[list[float]],
    ) -> None:
        """Persist document chunks and their embedding vectors."""

        if len(chunks) != len(embeddings):
            raise ValueError(
                "The number of chunks must match the number of embeddings."
            )

        if not chunks:
            logger.debug("vector_store_add_skipped reason=no_chunks")
            return

        if any(not embedding for embedding in embeddings):
            raise ValueError("Embedding vectors cannot be empty.")

        dimensions = {len(embedding) for embedding in embeddings}

        if len(dimensions) != 1:
            raise ValueError("All embedding vectors must have equal dimensions.")

        logger.info(
            "vector_storage_started chunk_count=%s dimensions=%s",
            len(chunks),
            len(embeddings[0]),
        )

        embedding_array = np.asarray(embeddings, dtype=np.float32)

        self.collection.upsert(
            ids=[chunk.chunk_id for chunk in chunks],
            embeddings=embedding_array,
            documents=[chunk.text for chunk in chunks],
            metadatas=[
                {
                    "document_id": str(chunk.document_id),
                    "chunk_index": chunk.chunk_index,
                    "page_number": chunk.page_number,
                }
                for chunk in chunks
            ],
        )

        logger.info(
            "vector_storage_completed chunk_count=%s collection=%s",
            len(chunks),
            self.collection_name,
        )

    def delete_document(self, document_id: UUID) -> None:
        """Delete all vectors belonging to a document."""

        logger.info(
            "vector_deletion_started document_id=%s",
            document_id,
        )

        self.collection.delete(
            where=self._document_filter(document_id),
        )

        logger.info(
            "vector_deletion_completed document_id=%s",
            document_id,
        )

    def count(self) -> int:
        """Return the number of stored vectors."""

        return int(self.collection.count())

    def search(
        self,
        query_embedding: list[float],
        top_k: int = 5,
        document_id: UUID | None = None,
    ) -> list[dict[str, object]]:
        """Find the most similar chunks in the vector collection."""

        if not query_embedding:
            raise ValueError("Query embedding cannot be empty.")

        if top_k <= 0:
            raise ValueError("top_k must be greater than zero.")

        where: Where | None = (
            self._document_filter(document_id) if document_id is not None else None
        )

        available_count = self.collection.count()

        if available_count == 0:
            logger.info(
                "vector_search_completed result_count=0 reason=empty_collection"
            )
            return []

        result_limit = min(top_k, available_count)

        logger.info(
            "vector_search_started top_k=%s document_filter=%s",
            result_limit,
            document_id is not None,
        )

        query_array = np.asarray(
            [query_embedding],
            dtype=np.float32,
        )

        results = self.collection.query(
            query_embeddings=query_array,
            n_results=result_limit,
            where=where,
            include=["documents", "metadatas", "distances"],
        )

        if (
            not results["ids"]
            or results["documents"] is None
            or results["metadatas"] is None
            or results["distances"] is None
        ):
            return []

        ids = results["ids"][0]
        documents = results["documents"][0]
        metadatas = results["metadatas"][0]
        distances = results["distances"][0]

        retrieved: list[dict[str, object]] = []

        for chunk_id, text, metadata, distance in zip(
            ids,
            documents,
            metadatas,
            distances,
            strict=False,
        ):
            if text is None or metadata is None or distance is None:
                continue

            metadata_dict = dict(metadata)

            retrieved.append(
                {
                    "chunk_id": chunk_id,
                    "document_id": self._metadata_string(
                        metadata_dict,
                        "document_id",
                    ),
                    "chunk_index": self._metadata_int(
                        metadata_dict,
                        "chunk_index",
                    ),
                    "page_number": self._metadata_int(
                        metadata_dict,
                        "page_number",
                    ),
                    "text": text,
                    "distance": float(distance),
                    "similarity": 1.0 - float(distance),
                }
            )

        logger.info(
            "vector_search_completed result_count=%s",
            len(retrieved),
        )

        return retrieved

    def get_document_chunks(self, document_id: UUID) -> list[DocumentChunk]:
        """Retrieve all chunks belonging to a document in chunk order."""

        logger.info(
            "document_chunks_retrieval_started document_id=%s",
            document_id,
        )

        results = self.collection.get(
            where=self._document_filter(document_id),
            include=["documents", "metadatas"],
        )

        documents = results["documents"] or []
        metadatas = results["metadatas"] or []

        chunks: list[DocumentChunk] = []

        for chunk_id, text, metadata in zip(
            results["ids"],
            documents,
            metadatas,
            strict=False,
        ):
            if text is None or metadata is None:
                continue

            metadata_dict = dict(metadata)

            chunks.append(
                DocumentChunk(
                    chunk_id=chunk_id,
                    document_id=UUID(
                        self._metadata_string(metadata_dict, "document_id")
                    ),
                    chunk_index=self._metadata_int(
                        metadata_dict,
                        "chunk_index",
                    ),
                    page_number=self._metadata_int(
                        metadata_dict,
                        "page_number",
                    ),
                    text=text,
                )
            )

        # ChromaDB does not guarantee the order we need for display.
        chunks.sort(key=lambda chunk: chunk.chunk_index)

        logger.info(
            "document_chunks_retrieval_completed document_id=%s chunk_count=%s",
            document_id,
            len(chunks),
        )

        return chunks
