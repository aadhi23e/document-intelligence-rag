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
