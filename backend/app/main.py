# uv run fastapi dev app/main.py
import logging
from time import perf_counter
from uuid import uuid4

from fastapi import FastAPI, Request
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response

from app.api.routes import documents, health
from app.core.config import Settings, get_settings
from app.core.exception_handlers import app_exception_handler
from app.core.exceptions import AppException
from app.core.logging_config import configure_logging
from app.repositories.document_repository import DocumentRepository
from app.services.document_service import DocumentService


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

    application.state.document_service = DocumentService(
        repository=repository,
        upload_dir=application_settings.upload_dir,
        max_upload_size_bytes=application_settings.max_upload_size_bytes,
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

    logger.info("Application initialization completed")

    return application


app = create_app()
