
import logging
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter
from uuid import UUID, uuid4

from app.core.exceptions import AppException
from app.repositories.document_repository import DocumentRepository
from app.schemas.document import (
    DocumentResponse,
    DocumentStatus,
    PageContent,
)
from app.services.pdf_service import extract_pdf_text

logger = logging.getLogger(__name__)


class DocumentService:
    """Coordinates PDF ingestion, storage, and document operations."""

    def __init__(
        self,
        repository: DocumentRepository,
        upload_dir: Path,
        max_upload_size_bytes: int,
    ) -> None:
        self.repository = repository
        self.upload_dir = upload_dir
        self.max_upload_size_bytes = max_upload_size_bytes

        self.upload_dir.mkdir(parents=True, exist_ok=True)

        logger.info(
            "document_service_initialized upload_dir=%s max_upload_size_bytes=%s",
            self.upload_dir,
            self.max_upload_size_bytes,
        )

    def upload(
        self,
        filename: str,
        file_content: bytes,
    ) -> DocumentResponse:
        """Validate, extract, and persist an uploaded PDF."""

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

        logger.info(
            "pdf_extraction_started document_id=%s",
            document_id,
        )

        extraction_start = perf_counter()

        try:
            pages = extract_pdf_text(file_content)
        except Exception:
            logger.exception(
                "pdf_extraction_failed document_id=%s",
                document_id,
            )
            raise

        extraction_duration = (perf_counter() - extraction_start) * 1000

        logger.info(
            "pdf_extraction_completed document_id=%s page_count=%s duration_ms=%.2f",
            document_id,
            len(pages),
            extraction_duration,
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

        try:
            logger.info(
                "document_file_storage_started document_id=%s",
                document_id,
            )

            file_path.write_bytes(file_content)

            logger.info(
                "document_file_storage_completed document_id=%s",
                document_id,
            )

            logger.info(
                "document_metadata_storage_started document_id=%s",
                document_id,
            )

            self.repository.create(document, pages)

            logger.info(
                "document_metadata_storage_completed document_id=%s",
                document_id,
            )

        except Exception:
            logger.exception(
                "document_persistence_failed document_id=%s",
                document_id,
            )

            try:
                file_path.unlink(missing_ok=True)
            except OSError:
                logger.exception(
                    "document_file_cleanup_failed document_id=%s",
                    document_id,
                )

            raise

        total_duration = (perf_counter() - start_time) * 1000

        logger.info(
            "document_upload_completed document_id=%s page_count=%s duration_ms=%.2f",
            document_id,
            len(pages),
            total_duration,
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

        logger.debug(
            "document_retrieval_started document_id=%s",
            document_id,
        )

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

        logger.debug(
            "document_retrieval_completed document_id=%s",
            document_id,
        )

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

    def delete_document(self, document_id: UUID) -> None:
        """Delete document metadata and its original PDF."""

        logger.info(
            "document_deletion_started document_id=%s",
            document_id,
        )

        self.get_document(document_id)

        file_path = self.upload_dir / f"{document_id}.pdf"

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

        try:
            file_path.unlink(missing_ok=True)
        except OSError:
            logger.exception(
                "document_file_cleanup_failed document_id=%s",
                document_id,
            )
            raise

        logger.info(
            "document_deletion_completed document_id=%s",
            document_id,
        )
