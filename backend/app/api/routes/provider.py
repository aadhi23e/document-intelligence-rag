import logging
from typing import cast

from fastapi import APIRouter, HTTPException, Request, Response, status

from app.schemas.provider import (
    ProviderConfigurationRequest,
    ProviderStatusResponse,
)
from app.services.generation_service import (
    GeminiGenerationService,
    ProviderConfigurationError,
)

logger = logging.getLogger(__name__)

router = APIRouter()


def get_generation_service(request: Request) -> GeminiGenerationService:
    return cast(
        GeminiGenerationService,
        request.app.state.generation_service,
    )


@router.get(
    "/provider",
    response_model=ProviderStatusResponse,
)
def get_provider_status(request: Request) -> ProviderStatusResponse:
    service = get_generation_service(request)
    return ProviderStatusResponse(**service.get_status())


@router.put(
    "/provider",
    response_model=ProviderStatusResponse,
)
def configure_provider(
    payload: ProviderConfigurationRequest,
    request: Request,
) -> ProviderStatusResponse:
    service = get_generation_service(request)

    try:
        service.configure(
            api_key=payload.api_key.get_secret_value(),
            model_name=payload.model_name,
        )
    except ProviderConfigurationError as exc:
        logger.warning(
            "provider_configuration_rejected request_id=%s",
            getattr(request.state, "request_id", None),
        )
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc

    logger.info(
        "provider_configuration_saved request_id=%s",
        getattr(request.state, "request_id", None),
    )

    return ProviderStatusResponse(**service.get_status())


@router.delete(
    "/provider",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_provider_configuration(request: Request) -> Response:
    service = get_generation_service(request)
    service.remove_api_key()

    logger.info(
        "provider_configuration_deleted request_id=%s",
        getattr(request.state, "request_id", None),
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
