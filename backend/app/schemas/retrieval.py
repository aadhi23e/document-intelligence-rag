from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SearchRequest(BaseModel):
    """Input for semantic document search."""

    query: str = Field(min_length=1, max_length=4000)
    top_k: int = Field(default=5, ge=1, le=20)
    document_id: UUID | None = None

    model_config = ConfigDict(str_strip_whitespace=True)


class RetrievedChunk(BaseModel):
    """A relevant document chunk returned by vector search."""

    chunk_id: str
    document_id: UUID
    chunk_index: int = Field(ge=0)
    page_number: int = Field(ge=1)
    text: str
    distance: float
    similarity: float


class SearchResponse(BaseModel):
    """Results returned by semantic search."""

    query: str
    results: list[RetrievedChunk]
    result_count: int
