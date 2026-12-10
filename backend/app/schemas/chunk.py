from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DocumentChunk(BaseModel):
    """A searchable text chunk extracted from a document."""

    chunk_id: str
    document_id: UUID
    chunk_index: int = Field(ge=0)
    page_number: int = Field(ge=1)
    text: str = Field(min_length=1)

    model_config = ConfigDict(frozen=True)


class PaginatedDocumentChunks(BaseModel):
    """A paginated collection of chunks belonging to a document."""

    items: list[DocumentChunk]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    page_size: int = Field(ge=1)
    total_pages: int = Field(ge=0)
    has_next: bool
    has_previous: bool
