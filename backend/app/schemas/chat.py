from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ChatRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4000)
    top_k: int = Field(default=5, ge=1, le=20)
    document_id: UUID | None = None

    model_config = ConfigDict(str_strip_whitespace=True)


class ChatCitation(BaseModel):
    source_id: str
    document_id: UUID
    filename: str
    page_number: int = Field(ge=1)
    chunk_id: str
    similarity: float


class ChatResponse(BaseModel):
    query: str
    answer: str
    citations: list[ChatCitation]
    retrieved_count: int
