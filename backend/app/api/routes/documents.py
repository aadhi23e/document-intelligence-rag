from typing import Annotated, cast
from uuid import UUID

from fastapi import APIRouter, File, Query, Request, UploadFile
from fastapi.responses import Response

from app.core.config import Settings
from app.schemas.document import DocumentResponse, PageContent
from app.services.document_service import DocumentService

from app.schemas.chunk import PaginatedDocumentChunks

router = APIRouter()


def get_document_service(request: Request) -> DocumentService:
    """Retrieve the document service from application state."""

    return cast(DocumentService, request.app.state.document_service)


@router.post(
    "/documents/upload",
    response_model=DocumentResponse,
    status_code=201,
)
async def upload_document(
    request: Request,
    file: Annotated[UploadFile, File()],
) -> DocumentResponse:
    """Upload and process a PDF document."""

    service = get_document_service(request)
    settings = cast(Settings, request.app.state.settings)

    content = await file.read(settings.max_upload_size_bytes + 1)

    return service.upload(
        filename=file.filename or "",
        file_content=content,
    )


@router.get("/documents", response_model=list[DocumentResponse])
def list_documents(request: Request) -> list[DocumentResponse]:
    """Return all uploaded documents."""

    return get_document_service(request).list_documents()


@router.get(
    "/documents/{document_id}",
    response_model=DocumentResponse,
)
def get_document(
    document_id: UUID,
    request: Request,
) -> DocumentResponse:
    """Return a document by its ID."""

    return get_document_service(request).get_document(document_id)


@router.get(
    "/documents/{document_id}/pages",
    response_model=list[PageContent],
)
def get_document_pages(
    document_id: UUID,
    request: Request,
) -> list[PageContent]:
    """Return extracted pages for a document."""

    return get_document_service(request).get_document_pages(document_id)


@router.delete("/documents/{document_id}", status_code=204)
def delete_document(
    document_id: UUID,
    request: Request,
) -> Response:
    """Delete a document and its associated data."""

    get_document_service(request).delete_document(document_id)

    return Response(status_code=204)


@router.get(
    "/documents/{document_id}/chunks",
    response_model=PaginatedDocumentChunks,
)
def get_document_chunks(
    document_id: UUID,
    request: Request,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
) -> PaginatedDocumentChunks:
    """Return paginated chunks for a document."""

    return get_document_service(request).get_document_chunks(
        document_id=document_id,
        page=page,
        page_size=page_size,
    )
