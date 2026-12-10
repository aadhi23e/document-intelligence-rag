
import logging
from typing import cast

from fastapi import APIRouter, HTTPException, Request

from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import ChatService
from app.services.generation_service import (
    GenerationError,
    GenerationNotConfiguredError,
)

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    request: Request,
) -> ChatResponse:
    service = cast(ChatService, request.app.state.chat_service)

    request_id = getattr(request.state, "request_id", None)

    try:
        return service.answer(
            query=payload.query,
            top_k=payload.top_k,
            document_id=payload.document_id,
            request_id=request_id,
        )

    except GenerationNotConfiguredError as exc:
        logger.error(
            "chat_generation_not_configured request_id=%s",
            request_id,
        )
        raise HTTPException(
            status_code=503,
            detail="Answer generation is not configured.",
        ) from exc

    except GenerationError as exc:
        logger.error(
            "chat_generation_error request_id=%s",
            request_id,
        )
        raise HTTPException(
            status_code=502,
            detail="The answer generation provider failed.",
        ) from exc
