# uv run fastapi dev app/main.py
import logging
from time import perf_counter
from uuid import uuid4

from fastapi import FastAPI, Request
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response

from app.api.routes import documents, health, search
from app.core.config import Settings, get_settings
from app.core.exception_handlers import app_exception_handler
from app.core.exceptions import AppException
from app.core.logging_config import configure_logging
from app.repositories.document_repository import DocumentRepository
from app.services.document_service import DocumentService

from app.services.embedding_service import EmbeddingService
from app.services.vector_store_service import VectorStoreService
from app.services.retrieval_service import RetrievalService

from app.api.routes import chat
from app.services.chat_service import ChatService
from app.services.generation_service import GeminiGenerationService
from app.services.prompt_service import PromptService

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application."""

    application_settings = settings or get_settings()

    configure_logging(application_settings.log_level)

    logger.info(
        "Starting application name=%s version=%s environment=%s",
        application_settings.app_name,
        application_settings.app_version,
        application_settings.environment,
    )

    application = FastAPI(
        title=application_settings.app_name,
        version=application_settings.app_version,
        description=(
            "A document intelligence application using Retrieval-Augmented Generation."
        ),
    )

    application.state.settings = application_settings

    @application.middleware("http")
    async def request_id_middleware(
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        """Log HTTP requests and preserve request IDs."""

        request_id = request.headers.get("X-Request-ID") or str(uuid4())

        request.state.request_id = request_id

        start_time = perf_counter()

        logger.info(
            "request_started method=%s path=%s request_id=%s",
            request.method,
            request.url.path,
            request_id,
        )

        try:
            response = await call_next(request)

        except Exception:
            duration_ms = (perf_counter() - start_time) * 1000

            logger.exception(
                "request_failed method=%s path=%s request_id=%s duration_ms=%.2f",
                request.method,
                request.url.path,
                request_id,
                duration_ms,
            )

            raise

        duration_ms = (perf_counter() - start_time) * 1000

        response.headers["X-Request-ID"] = request_id

        log_message = (
            "request_completed method=%s path=%s status_code=%s "
            "request_id=%s duration_ms=%.2f"
        )

        log_arguments = (
            request.method,
            request.url.path,
            response.status_code,
            request_id,
            duration_ms,
        )

        if response.status_code >= 500:
            logger.error(log_message, *log_arguments)
        elif response.status_code >= 400:
            logger.warning(log_message, *log_arguments)
        else:
            logger.info(log_message, *log_arguments)

        return response


    logger.info("Initializing document repository")

    repository = DocumentRepository(application_settings.database_path)
    repository.initialize()

    application.state.document_repository = repository

    logger.info("Initializing embedding service")

    embedding_service = EmbeddingService(
        model_name=application_settings.embedding_model_name,
        device=application_settings.embedding_device,
        batch_size=application_settings.embedding_batch_size,
    )

    logger.info("Initializing vector store service")

    vector_store_service = VectorStoreService(
        persist_dir=application_settings.chroma_persist_dir,
        collection_name=application_settings.chroma_collection_name,
    )

    logger.info("Initializing document service")

    application.state.document_service = DocumentService(
        repository=repository,
        upload_dir=application_settings.upload_dir,
        max_upload_size_bytes=application_settings.max_upload_size_bytes,
        chunk_size_words=application_settings.chunk_size_words,
        chunk_overlap_words=application_settings.chunk_overlap_words,
        embedding_service=embedding_service,
        vector_store_service=vector_store_service,
    )

    logger.info("Initializing retrieval service")

    application.state.retrieval_service = RetrievalService(
        embedding_service=embedding_service,
        vector_store_service=vector_store_service,
    )

    logger.info("Initializing Gemini generation service")

    generation_service = GeminiGenerationService(application_settings)

    logger.info("Initializing RAG chat service")

    application.state.chat_service = ChatService(
        retrieval_service=application.state.retrieval_service,
        generation_service=generation_service,
        prompt_service=PromptService(),
        document_repository=repository,
    )

    logger.info("Initializing retrieval service")

    application.state.retrieval_service = RetrievalService(
        embedding_service=embedding_service,
        vector_store_service=vector_store_service,
    )

    application.add_exception_handler(
        AppException,
        app_exception_handler,
    )

    application.include_router(
        health.router,
        prefix=application_settings.api_v1_prefix,
        tags=["Health"],
    )

    application.include_router(
        documents.router,
        prefix=application_settings.api_v1_prefix,
        tags=["Documents"],
    )

    application.include_router(
        search.router,
        prefix=application_settings.api_v1_prefix,
        tags=["Search"],
    )

    application.include_router(
        chat.router,
        prefix=application_settings.api_v1_prefix,
        tags=["Chat"],
    )

    logger.info("Application initialization completed")

    return application


app = create_app()
