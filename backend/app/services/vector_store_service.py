import logging
from pathlib import Path
from uuid import UUID

import chromadb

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

        self.collection.upsert(
            ids=[chunk.chunk_id for chunk in chunks],
            embeddings=embeddings,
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
            where={"document_id": str(document_id)},
        )

        logger.info(
            "vector_deletion_completed document_id=%s",
            document_id,
        )

    def count(self) -> int:
        """Return the number of stored vectors."""

        return int(self.collection.count())
