from typing import cast

from fastapi import APIRouter, Request

from app.schemas.retrieval import SearchRequest, SearchResponse
from app.services.retrieval_service import RetrievalService

router = APIRouter()


@router.post("/search", response_model=SearchResponse)
def search_documents(
    payload: SearchRequest,
    request: Request,
) -> SearchResponse:
    """Search uploaded documents using semantic similarity."""

    retrieval_service = cast(
        RetrievalService,
        request.app.state.retrieval_service,
    )

    results = retrieval_service.search(
        query=payload.query,
        top_k=payload.top_k,
        document_id=payload.document_id,
    )

    return SearchResponse(
        query=payload.query,
        results=results,
        result_count=len(results),
    )
