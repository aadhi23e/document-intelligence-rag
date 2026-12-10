import logging
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter
from uuid import UUID, uuid4

from app.core.exceptions import AppException
from app.repositories.document_repository import DocumentRepository
from app.schemas.chunk import DocumentChunk, PaginatedDocumentChunks
from app.schemas.document import (
    DocumentResponse,
    DocumentStatus,
    PageContent,
)
from app.services.chunking_service import chunk_document
from app.services.embedding_service import EmbeddingService
from app.services.pdf_service import extract_pdf_text
from app.services.vector_store_service import VectorStoreService

logger = logging.getLogger(__name__)


class DocumentService:
    """Coordinate PDF ingestion, chunking, embedding, and storage."""

    def __init__(
        self,
        repository: DocumentRepository,
        upload_dir: Path,
        max_upload_size_bytes: int,
        chunk_size_words: int,
        chunk_overlap_words: int,
        embedding_service: EmbeddingService,
        vector_store_service: VectorStoreService,
    ) -> None:
        self.repository = repository
        self.upload_dir = upload_dir
        self.max_upload_size_bytes = max_upload_size_bytes
        self.chunk_size_words = chunk_size_words
        self.chunk_overlap_words = chunk_overlap_words
        self.embedding_service = embedding_service
        self.vector_store_service = vector_store_service

        self.upload_dir.mkdir(parents=True, exist_ok=True)

        logger.info(
            "document_service_initialized upload_dir=%s "
            "max_upload_size_bytes=%s chunk_size_words=%s "
            "chunk_overlap_words=%s",
            self.upload_dir,
            self.max_upload_size_bytes,
            self.chunk_size_words,
            self.chunk_overlap_words,
        )

    def _cleanup_failed_upload(
        self,
        document_id: UUID,
        file_path: Path,
        *,
        vector_write_attempted: bool,
        repository_write_attempted: bool,
    ) -> None:
        """Attempt to remove every resource created by a failed upload."""

        if repository_write_attempted:
            try:
                self.repository.delete(document_id)
                logger.info(
                    "document_metadata_rollback_completed document_id=%s",
                    document_id,
                )
            except Exception:
                logger.exception(
                    "document_metadata_rollback_failed document_id=%s",
                    document_id,
                )

        if vector_write_attempted:
            try:
                self.vector_store_service.delete_document(document_id)
                logger.info(
                    "document_vector_rollback_completed document_id=%s",
                    document_id,
                )
            except Exception:
                logger.exception(
                    "document_vector_rollback_failed document_id=%s",
                    document_id,
                )

        try:
            file_path.unlink(missing_ok=True)
        except OSError:
            logger.exception(
                "document_file_rollback_failed document_id=%s",
                document_id,
            )

    def upload(
        self,
        filename: str,
        file_content: bytes,
    ) -> DocumentResponse:
        """Validate, process, and persist an uploaded PDF."""

        start_time = perf_counter()
        document_id = uuid4()
        safe_filename = filename.replace("\\", "/").split("/")[-1]

        logger.info(
            "document_upload_started document_id=%s filename=%s file_size=%s",
            document_id,
            safe_filename,
            len(file_content),
        )

        if not safe_filename.lower().endswith(".pdf"):
            logger.warning(
                "document_upload_rejected document_id=%s reason=unsupported_file_type",
                document_id,
            )
            raise AppException(
                "Only PDF documents are supported.",
                code="UNSUPPORTED_FILE_TYPE",
                status_code=415,
            )

        if len(file_content) > self.max_upload_size_bytes:
            logger.warning(
                "document_upload_rejected document_id=%s reason=file_too_large size=%s",
                document_id,
                len(file_content),
            )
            raise AppException(
                "The uploaded file exceeds the maximum allowed size.",
                code="FILE_TOO_LARGE",
                status_code=413,
            )

        if not file_content:
            logger.warning(
                "document_upload_rejected document_id=%s reason=empty_file",
                document_id,
            )
            raise AppException(
                "The uploaded file is empty.",
                code="EMPTY_FILE",
                status_code=422,
            )

        # Stage 1: Extract PDF text while preserving page numbers.
        extraction_start = perf_counter()
        logger.info("pdf_extraction_started document_id=%s", document_id)

        try:
            pages = extract_pdf_text(file_content)
        except Exception:
            logger.exception("pdf_extraction_failed document_id=%s", document_id)
            raise

        logger.info(
            "pdf_extraction_completed document_id=%s page_count=%s duration_ms=%.2f",
            document_id,
            len(pages),
            (perf_counter() - extraction_start) * 1000,
        )

        # Stage 2: Split extracted text into chunks.
        chunking_start = perf_counter()
        logger.info("document_chunking_started document_id=%s", document_id)

        try:
            chunks: list[DocumentChunk] = chunk_document(
                document_id=document_id,
                pages=pages,
                chunk_size_words=self.chunk_size_words,
                chunk_overlap_words=self.chunk_overlap_words,
            )
        except Exception:
            logger.exception("document_chunking_failed document_id=%s", document_id)
            raise

        logger.info(
            (
                "document_chunking_completed"
                "document_id=%s chunk_count=%s duration_ms=%.2f"
            ),
            document_id,
            len(chunks),
            (perf_counter() - chunking_start) * 1000,
        )

        # Stage 3: Generate embeddings.
        embedding_start = perf_counter()
        logger.info(
            "document_embedding_started document_id=%s chunk_count=%s",
            document_id,
            len(chunks),
        )

        try:
            embeddings = self.embedding_service.embed_texts(
                [chunk.text for chunk in chunks]
            )
        except Exception:
            logger.exception("document_embedding_failed document_id=%s", document_id)
            raise

        if len(embeddings) != len(chunks):
            logger.error(
                "document_embedding_count_mismatch document_id=%s "
                "chunk_count=%s embedding_count=%s",
                document_id,
                len(chunks),
                len(embeddings),
            )
            raise RuntimeError(
                "The number of generated embeddings does not match the chunk count."
            )

        logger.info(
            "document_embedding_completed"
            "document_id=%s vector_count=%s duration_ms=%.2f",
            document_id,
            len(embeddings),
            (perf_counter() - embedding_start) * 1000,
        )

        document = DocumentResponse(
            id=document_id,
            filename=safe_filename,
            content_type="application/pdf",
            file_size=len(file_content),
            page_count=len(pages),
            status=DocumentStatus.COMPLETED,
            created_at=datetime.now(UTC),
        )

        file_path = self.upload_dir / f"{document_id}.pdf"

        vector_write_attempted = False
        repository_write_attempted = False

        try:
            # Stage 4: Store the original PDF.
            logger.info("document_file_storage_started document_id=%s", document_id)
            file_path.write_bytes(file_content)
            logger.info("document_file_storage_completed document_id=%s", document_id)

            # Stage 5: Persist chunks and embeddings in ChromaDB.
            if chunks:
                vector_write_attempted = True

                logger.info(
                    "document_vector_storage_started document_id=%s chunk_count=%s",
                    document_id,
                    len(chunks),
                )

                self.vector_store_service.add_chunks(chunks, embeddings)

                logger.info(
                    "document_vector_storage_completed document_id=%s chunk_count=%s",
                    document_id,
                    len(chunks),
                )

            # Stage 6: Persist document metadata and extracted pages in SQLite.
            logger.info(
                "document_metadata_storage_started document_id=%s",
                document_id,
            )

            repository_write_attempted = True
            self.repository.create(document, pages)

            logger.info(
                "document_metadata_storage_completed document_id=%s",
                document_id,
            )

        except Exception:
            logger.exception(
                "document_ingestion_persistence_failed document_id=%s",
                document_id,
            )

            self._cleanup_failed_upload(
                document_id,
                file_path,
                vector_write_attempted=vector_write_attempted,
                repository_write_attempted=repository_write_attempted,
            )
            raise

        logger.info(
            "document_upload_completed document_id=%s page_count=%s "
            "chunk_count=%s duration_ms=%.2f",
            document_id,
            len(pages),
            len(chunks),
            (perf_counter() - start_time) * 1000,
        )

        return document

    def list_documents(self) -> list[DocumentResponse]:
        """Return all uploaded documents."""

        logger.debug("document_list_requested")
        documents = self.repository.list_all()

        logger.info(
            "document_list_completed document_count=%s",
            len(documents),
        )
        return documents

    def get_document(self, document_id: UUID) -> DocumentResponse:
        """Return document metadata by ID."""

        logger.debug("document_retrieval_started document_id=%s", document_id)
        document = self.repository.get(document_id)

        if document is None:
            logger.warning(
                "document_retrieval_failed document_id=%s reason=not_found",
                document_id,
            )
            raise AppException(
                "Document not found.",
                code="DOCUMENT_NOT_FOUND",
                status_code=404,
            )

        logger.debug("document_retrieval_completed document_id=%s", document_id)
        return document

    def get_document_pages(self, document_id: UUID) -> list[PageContent]:
        """Return extracted pages for an existing document."""

        self.get_document(document_id)
        pages = self.repository.get_pages(document_id)

        logger.info(
            "document_pages_retrieved document_id=%s page_count=%s",
            document_id,
            len(pages),
        )
        return pages

    def get_document_chunks(
        self,
        document_id: UUID,
        page: int,
        page_size: int,
    ) -> PaginatedDocumentChunks:
        """Return paginated chunks for an existing document."""

        if page < 1:
            raise ValueError("Page must be greater than or equal to 1.")

        if page_size < 1:
            raise ValueError("Page size must be greater than or equal to 1.")

        # Ensure the requested document exists in SQLite.
        self.get_document(document_id)

        # Retrieve and sort all matching chunks from ChromaDB.
        chunks = self.vector_store_service.get_document_chunks(document_id)

        total = len(chunks)
        total_pages = (total + page_size - 1) // page_size

        start = (page - 1) * page_size
        end = start + page_size

        items = chunks[start:end]

        logger.info(
            "document_chunks_page_retrieved document_id=%s "
            "page=%s page_size=%s total=%s returned=%s",
            document_id,
            page,
            page_size,
            total,
            len(items),
        )

        return PaginatedDocumentChunks(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_previous=page > 1 and total > 0,
        )

    def delete_document(self, document_id: UUID) -> None:
        """Delete document metadata, vectors, and its original PDF."""

        logger.info("document_deletion_started document_id=%s", document_id)
        self.get_document(document_id)

        # Delete vectors before removing the document metadata.
        self.vector_store_service.delete_document(document_id)

        if not self.repository.delete(document_id):
            logger.warning(
                "document_deletion_failed document_id=%s reason=not_found",
                document_id,
            )
            raise AppException(
                "Document not found.",
                code="DOCUMENT_NOT_FOUND",
                status_code=404,
            )

        file_path = self.upload_dir / f"{document_id}.pdf"

        try:
            file_path.unlink(missing_ok=True)
        except OSError:
            logger.exception(
                "document_file_cleanup_failed document_id=%s",
                document_id,
            )
            raise

        logger.info("document_deletion_completed document_id=%s", document_id)
