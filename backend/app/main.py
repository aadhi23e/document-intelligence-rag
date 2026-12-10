
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from time import perf_counter
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response

from app.api.routes import chat, documents, health, search
from app.core.config import Settings, get_settings
from app.core.exception_handlers import app_exception_handler
from app.core.exceptions import AppException
from app.core.logging_config import configure_logging
from app.repositories.document_repository import DocumentRepository
from app.services.chat_service import ChatService
from app.services.document_service import DocumentService
from app.services.embedding_service import EmbeddingService
from app.services.generation_service import GeminiGenerationService
from app.services.prompt_service import PromptService
from app.services.retrieval_service import RetrievalService
from app.services.vector_store_service import VectorStoreService

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application."""

    application_settings = settings or get_settings()

    configure_logging(application_settings.log_level)

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        """Initialize shared services and manage application lifecycle."""

        logger.info(
            "application_startup_started name=%s version=%s environment=%s",
            application_settings.app_name,
            application_settings.app_version,
            application_settings.environment,
        )

        # 1. Initialize document repository.
        logger.info("repository_initialization_started")

        repository = DocumentRepository(
            application_settings.database_path,
        )
        repository.initialize()

        # 2. Initialize shared embedding service.
        logger.info("embedding_service_initialization_started")

        embedding_service = EmbeddingService(
            model_name=application_settings.embedding_model_name,
            device=application_settings.embedding_device,
            batch_size=application_settings.embedding_batch_size,
        )

        # 3. Initialize shared vector store.
        logger.info("vector_store_initialization_started")

        vector_store_service = VectorStoreService(
            persist_dir=application_settings.chroma_persist_dir,
            collection_name=application_settings.chroma_collection_name,
        )

        # 4. Initialize document ingestion service.
        document_service = DocumentService(
            repository=repository,
            upload_dir=application_settings.upload_dir,
            max_upload_size_bytes=application_settings.max_upload_size_bytes,
            chunk_size_words=application_settings.chunk_size_words,
            chunk_overlap_words=application_settings.chunk_overlap_words,
            embedding_service=embedding_service,
            vector_store_service=vector_store_service,
        )

        # 5. Initialize retrieval service using shared instances.
        retrieval_service = RetrievalService(
            embedding_service=embedding_service,
            vector_store_service=vector_store_service,
        )

        # 6. Initialize prompt and generation services.
        prompt_service = PromptService()

        generation_service = GeminiGenerationService(
            application_settings,
        )

        # 7. Initialize chat service using existing instances.
        chat_service = ChatService(
            retrieval_service=retrieval_service,
            document_repository=repository,
            generation_service=generation_service,
            prompt_service=prompt_service,
            min_retrieval_similarity=(
                application_settings.min_retrieval_similarity
            ),
            embedding_model_name=application_settings.embedding_model_name,
        )

        # 8. Expose shared instances to API routes.
        application.state.settings = application_settings
        application.state.document_repository = repository
        application.state.embedding_service = embedding_service
        application.state.vector_store_service = vector_store_service
        application.state.document_service = document_service
        application.state.retrieval_service = retrieval_service
        application.state.prompt_service = prompt_service
        application.state.generation_service = generation_service
        application.state.chat_service = chat_service

        logger.info("application_startup_completed")

        try:
            yield
        finally:
            logger.info("application_shutdown_started")

            # Add explicit cleanup when services acquire resources
            # that expose a supported close operation.

            logger.info("application_shutdown_completed")

    application = FastAPI(
        title=application_settings.app_name,
        version=application_settings.app_version,
        description=(
            "A document intelligence application using "
            "Retrieval-Augmented Generation."
        ),
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=application_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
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
                "request_failed method=%s path=%s "
                "request_id=%s duration_ms=%.2f",
                request.method,
                request.url.path,
                request_id,
                duration_ms,
            )
            raise

        duration_ms = (perf_counter() - start_time) * 1000

        response.headers["X-Request-ID"] = request_id

        log_arguments = (
            request.method,
            request.url.path,
            response.status_code,
            request_id,
            duration_ms,
        )

        log_message = (
            "request_completed method=%s path=%s status_code=%s "
            "request_id=%s duration_ms=%.2f"
        )

        if response.status_code >= 500:
            logger.error(log_message, *log_arguments)
        elif response.status_code >= 400:
            logger.warning(log_message, *log_arguments)
        else:
            logger.info(log_message, *log_arguments)

        return response

    application.add_exception_handler(
        AppException,
        app_exception_handler,
    )

    # Register API routes.
    routers = [
        (health.router, "Health"),
        (documents.router, "Documents"),
        (search.router, "Search"),
        (chat.router, "Chat"),
    ]

    for router, tag in routers:
        application.include_router(
            router,
            prefix=application_settings.api_v1_prefix,
            tags=[tag],
        )

    return application


app = create_app()
