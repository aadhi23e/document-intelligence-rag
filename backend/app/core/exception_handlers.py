import logging

from fastapi import Request
from fastapi.responses import JSONResponse

from app.core.exceptions import AppException


logger = logging.getLogger(__name__)


async def app_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    """Convert application exceptions into consistent API responses."""

    if not isinstance(exc, AppException):
        raise exc

    request_id = getattr(request.state, "request_id", "unknown")

    log_message = (
        "application_error code=%s status_code=%s path=%s request_id=%s message=%s"
    )

    log_arguments = (
        exc.code,
        exc.status_code,
        request.url.path,
        request_id,
        exc.message,
    )

    if exc.status_code >= 500:
        logger.error(log_message, *log_arguments)
    else:
        logger.warning(log_message, *log_arguments)

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
            }
        },
    )
