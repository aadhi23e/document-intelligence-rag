from typing import cast

from fastapi import APIRouter, HTTPException, Request

from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import ChatService
from app.services.generation_service import (
    GenerationError,
    GenerationNotConfiguredError,
)

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
def chat_documents(
    payload: ChatRequest,
    request: Request,
) -> ChatResponse:
    chat_service = cast(
        ChatService,
        request.app.state.chat_service,
    )

    try:
        return chat_service.answer(
            query=payload.query,
            top_k=payload.top_k,
            document_id=payload.document_id,
        )
    except GenerationNotConfiguredError as exc:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "GENERATION_NOT_CONFIGURED",
                "message": "Configure GEMINI_API_KEY to use document chat.",
            },
        ) from exc
    except GenerationError as exc:
        raise HTTPException(
            status_code=502,
            detail={
                "code": "GENERATION_FAILED",
                "message": "The answer generation service failed.",
            },
        ) from exc
